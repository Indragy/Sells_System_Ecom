"""
Conversa com a IA (chat e relatório completo) — a única parte do Alfred que
chama a Anthropic.

Divisão por responsabilidade (antes tudo vivia aqui, com 2.200 linhas):
- `ia_prompts.py`: textos enviados à IA e o bloco <dados_nao_confiaveis>;
- `payload_analise.py`: pacote de dados e ajustes do chat (teto, promoção);
- `documentos.py`: documentos markdown montados 100% em Python;
- este módulo: chamada à IA com tempo limite e orçamento, ferramentas,
  conferência dos números do texto (`validador_ia`), registro de tokens e
  custo, e a resposta só com as contas quando a IA falha.

Os nomes dos módulos acima continuam importáveis daqui (compatibilidade).
Modo mock: sem ANTHROPIC_API_KEY, tudo funciona sem chamar a IA.
"""

from __future__ import annotations

import json
import logging
import os
import re
import time

import pandas as pd

import ferramentas_modos
import memoria_empresa
import modos
import rag
from analysis import (
    ErroPrecificacao,
    ResultadoAnalise,
    calcular_preco_venda,
)
from config_ia import (
    MAX_RETENTATIVAS_IA,
    PRECOS_USD_POR_MILHAO,
    TIMEOUT_SEGUNDOS_CHAT,
    TIMEOUT_SEGUNDOS_RELATORIO,
    modelo_configurado,
    novo_registro_uso,
    planejar_chamada,
    somar_uso,
)
from documentos import (  # noqa: F401 — reexportado: ai_report continua a porta de entrada
    CLASSIFICACAO_SAUDE_COMPRA_LABELS,
    NOMES_DOCUMENTOS,
    NOMES_MES_PT,
    NOMES_METODO_BACKTEST_COMPARATIVO,
    ROTULOS_CONFIANCA_PREVISAO,
    ROTULOS_PERIODO_HISTORICO,
    _construir_doc_backtest,
    _construir_doc_backtest_comparativo,
    _construir_doc_compras,
    _construir_doc_estoque,
    _construir_doc_vendas,
    _construir_documentos,
    _formatar_moeda,
    _formatar_numero_pt,
    _formatar_percentual,
    _frase_fatores_previsao,
    _gerar_relatorio_mock,
    _justificativa,
    _motivo_confianca_baixa,
    _previsao_com_confianca,
    _resumo_curto,
    _secao_alertas,
    _secao_rastreabilidade,
    _secao_saude_financeira,
    _texto_cobertura,
    construir_resposta_historico,
)
from historico import PERIODOS_NOMEADOS
from ia_prompts import (  # noqa: F401 — reexportado: ai_report continua a porta de entrada
    FERRAMENTAS_CHAT,
    MAX_RODADAS_TOOL_USE,
    MAX_TOKENS_CHAT,
    MAX_TOKENS_RESPOSTA,
    SECOES_OBRIGATORIAS,
    SYSTEM_PROMPT_CHAT,
    _bloco_dados_nao_confiaveis,
    _montar_conteudo_usuario,
    _montar_prompt,
    _montar_system_chat,
)
from payload_analise import (  # noqa: F401 — reexportado: ai_report continua a porta de entrada
    _PADRAO_TETO_ORCAMENTO,
    DIAS_DADOS_VELHOS_PADRAO,
    _recalcular_campos_dependentes_de_velocidade,
    _recalcular_totais_financeiros_apos_ajuste,
    _serializar,
    aplicar_promocao_planejada,
    aplicar_reforco_evento,
    aplicar_teto_orcamento,
    detectar_teto_orcamento_percentual,
    montar_payload,
    montar_payload_backtest,
    montar_payload_backtest_comparativo,
)
from validador_ia import validar_texto

logger = logging.getLogger("alfred.ia")

MODELO_PADRAO = modelo_configurado()  # ver src/config_ia.py (ALFRED_MODELO_IA)


def _gerar_relatorio_via_anthropic(payload: dict, modelo: str) -> str:
    cliente = _criar_cliente(TIMEOUT_SEGUNDOS_RELATORIO)
    prompt = _montar_prompt(payload)

    resposta = cliente.messages.create(
        model=modelo,
        max_tokens=MAX_TOKENS_RESPOSTA,
        messages=[{"role": "user", "content": prompt}],
    )
    texto = "".join(bloco.text for bloco in resposta.content if bloco.type == "text").strip()
    resultado = validar_texto(texto, payload)
    if resultado.ok:
        return texto
    logger.warning("Relatório da IA descartado: itens que não batem com os dados: %s", resultado.resumo())
    return (
        "> A versão escrita pela IA foi descartada porque citava valores que não existem nos dados "
        "calculados. Abaixo, o relatório montado só com as contas do Alfred.\n\n" + _gerar_relatorio_mock(payload)
    )


def gerar_relatorio_markdown(
    resultado: ResultadoAnalise,
    hoje: pd.Timestamp,
    modelo: str | None = None,
) -> str:
    """Gera o relatório final em markdown.

    Usa a API da Anthropic quando ANTHROPIC_API_KEY está definida; caso
    contrário, cai no modo mock (sem custo de API, útil para testar o
    pipeline). Em ambos os casos, os números vêm prontos de `analysis.py`.
    """
    payload = montar_payload(resultado, hoje)

    if not os.environ.get("ANTHROPIC_API_KEY"):
        return _gerar_relatorio_mock(payload)

    import anthropic

    try:
        return _gerar_relatorio_via_anthropic(payload, modelo or modelo_configurado())
    except anthropic.APIError as exc:
        logger.warning("IA indisponível no relatório (%s): saiu só a parte calculada", type(exc).__name__)
        return (
            "> A IA não respondeu (fora do ar ou tempo esgotado). Este é o relatório parcial, só com as "
            "contas do Alfred.\n\n" + _gerar_relatorio_mock(payload)
        )


PALAVRAS_GATILHO_ANALISE = (
    "analis",
    "relat",
    "sugest",
    "compra",
    "documento",
    "plano de compra",
    "prioriz",
)


def _pede_analise(mensagem: str) -> bool:
    texto = (mensagem or "").lower()
    return any(palavra in texto for palavra in PALAVRAS_GATILHO_ANALISE)


# Heurística simples por palavra-chave para o modo mock (sem IA real) também
# conseguir identificar consultas de período — mais limitada que o modelo de
# linguagem real (só reconhece frases comuns em português), mas evita que
# esse recurso só funcione com ANTHROPIC_API_KEY configurada.
FRASES_PERIODO_MOCK: tuple[tuple[str, str], ...] = (
    ("semana passada", "semana_anterior"),
    ("semana anterior", "semana_anterior"),
    ("essa semana", "semana_atual"),
    ("esta semana", "semana_atual"),
    ("mês passado", "mes_anterior"),
    ("mes passado", "mes_anterior"),
    ("mês anterior", "mes_anterior"),
    ("esse mês", "mes_atual"),
    ("este mês", "mes_atual"),
    ("trimestre passado", "trimestre_anterior"),
    ("trimestre anterior", "trimestre_anterior"),
    ("último trimestre", "trimestre_anterior"),
    ("ultimo trimestre", "trimestre_anterior"),
    ("esse trimestre", "trimestre_atual"),
    ("este trimestre", "trimestre_atual"),
    ("semestre passado", "semestre_anterior"),
    ("último semestre", "semestre_anterior"),
    ("esse semestre", "semestre_atual"),
    ("ano passado", "ano_anterior"),
    ("esse ano", "ano_atual"),
    ("este ano", "ano_atual"),
    ("últimos 7 dias", "ultimos_7_dias"),
    ("ultimos 7 dias", "ultimos_7_dias"),
    ("últimos 30 dias", "ultimos_30_dias"),
    ("ultimos 30 dias", "ultimos_30_dias"),
    ("últimos 90 dias", "ultimos_90_dias"),
    ("ultimos 90 dias", "ultimos_90_dias"),
    ("últimos 180 dias", "ultimos_180_dias"),
    ("ultimos 180 dias", "ultimos_180_dias"),
    ("últimos 365 dias", "ultimos_365_dias"),
    ("ultimos 365 dias", "ultimos_365_dias"),
)


def _detectar_periodo_mock(mensagem: str) -> str | None:
    texto = (mensagem or "").lower()
    for frase, periodo in FRASES_PERIODO_MOCK:
        if frase in texto:
            return periodo
    return None


def _resposta_mock(mensagem: str, payload: dict | None, arquivos_novos: bool) -> tuple[str, dict[str, str], str | None]:
    periodo_solicitado = _detectar_periodo_mock(mensagem)
    if periodo_solicitado is not None:
        return (
            "Deixa eu ver o histórico desse período (modo mock, sem ANTHROPIC_API_KEY configurada)...",
            {},
            periodo_solicitado,
        )

    if payload is None:
        return (
            "Modo mock (sem ANTHROPIC_API_KEY configurada): sou especializado em vendas, "
            "estoque e compras de e-commerce. Envie as 3 planilhas (vendas, estoque, "
            "fornecedores) para eu poder analisar e gerar os documentos.",
            {},
            None,
        )

    if not _pede_analise(mensagem):
        if arquivos_novos:
            return (
                "Recebi as 3 planilhas (modo mock, sem ANTHROPIC_API_KEY configurada). "
                'Quando quiser, peça a análise (ex.: "analise e sugira compras") que eu '
                "gero os 3 documentos separados.",
                {},
                None,
            )
        return (
            "Modo mock (sem ANTHROPIC_API_KEY configurada): não consigo responder perguntas "
            "livres agora, mas os dados da última análise continuam disponíveis. Peça a "
            "análise novamente ou configure a API da Anthropic para conversar livremente.",
            {},
            None,
        )

    resposta = (
        f"Analisei as 3 planilhas (modo mock, sem ANTHROPIC_API_KEY configurada). "
        f"{_resumo_curto(payload)} Gerei 3 documentos separados: análise de "
        f"vendas, análise de estoque e o plano de compras priorizado."
    )
    return resposta, _construir_documentos(payload), None


# Usado quando a chamada à IA teve sucesso (sem exceção, sem erro HTTP), mas
# o modelo devolveu texto vazio ou em branco — raro, mas acontece. Sem isso,
# o usuário via uma bolha de chat completamente vazia, sem nenhuma pista do
# que houve, obrigando a perguntar "funcionou?" de novo.
_RESPOSTA_VAZIA_FALLBACK = "Não consegui gerar uma resposta dessa vez. Pode reformular a pergunta ou tentar de novo?"


def _parsear_decisao_chat(texto: str) -> tuple[bool, str | None, str]:
    """Extrai a decisão (gerar documentos, consultar histórico de qual
    período) e a resposta de chat da saída curta do modelo. O modelo nunca
    escreve o conteúdo dos documentos nem os números do histórico aqui — só
    decide e responde; Python busca e anexa os números de verdade depois."""
    partes = re.split(r"^===(GERAR_DOCUMENTOS|CONSULTAR_HISTORICO|REPLY)===[ \t]*\n?", texto, flags=re.MULTILINE)
    if len(partes) <= 1:
        # O modelo não seguiu o formato de marcadores: trata tudo como
        # resposta de chat e, por segurança, não gera documentos nem consulta
        # histórico algum. Se o modelo não gerou texto nenhum (acontece
        # ocasionalmente, sem relação com o conteúdo da pergunta), isso NÃO
        # pode virar uma bolha de chat vazia sem nenhuma explicação — mesma
        # rede de segurança usada abaixo quando os marcadores são encontrados.
        return False, None, texto.strip() or _RESPOSTA_VAZIA_FALLBACK

    gerar = False
    periodo: str | None = None
    resposta = ""
    i = 1
    while i < len(partes) - 1:
        marcador = partes[i]
        conteudo = partes[i + 1].strip()
        if marcador == "GERAR_DOCUMENTOS":
            gerar = conteudo.strip().lower().startswith("sim")
        elif marcador == "CONSULTAR_HISTORICO":
            candidato = conteudo.strip().lower()
            # Só aceita um dos nomes de período realmente existentes — um
            # nome inventado pelo modelo é tratado como "nenhum" em vez de
            # quebrar a consulta ao histórico mais adiante.
            periodo = candidato if candidato in PERIODOS_NOMEADOS else None
        elif marcador == "REPLY":
            resposta = conteudo
        i += 2

    if not resposta:
        resposta = _RESPOSTA_VAZIA_FALLBACK
    return gerar, periodo, resposta


def _executar_ferramenta_chat(nome: str, entrada: dict, payload_atual: dict | None) -> tuple[str, dict | None]:
    """Executa uma ferramenta chamada pela IA. Só Python calcula aqui —
    a IA escolheu a ferramenta e o parâmetro, nunca o resultado. Retorna
    (texto para a IA ler como tool_result, payload atualizado)."""
    if nome == "ajustar_teto_orcamento":
        if payload_atual is None:
            return (
                "Não há plano de compras no contexto ainda (nenhuma planilha foi analisada "
                "nesta conversa) — não há o que ajustar.",
                payload_atual,
            )
        percentual = float(entrada["percentual"])
        payload_atualizado = aplicar_teto_orcamento(payload_atual, percentual)
        return json.dumps(payload_atualizado.get("financeiro"), ensure_ascii=False), payload_atualizado

    if nome == "calcular_preco_venda":
        try:
            resultado = calcular_preco_venda(
                custo_produto=float(entrada["custo_produto"]),
                margem_desejada_percentual=float(entrada["margem_desejada_percentual"]),
                despesas_percentual=float(entrada.get("despesas_percentual", 0) or 0),
                comissao_percentual=float(entrada.get("comissao_percentual", 0) or 0),
                taxa_fixa_canal=float(entrada.get("taxa_fixa_canal", 0) or 0),
                embalagem_reais=float(entrada.get("embalagem_reais", 0) or 0),
                frete_entrada_percentual=float(entrada.get("frete_entrada_percentual", 0) or 0),
                impostos_compra_percentual=float(entrada.get("impostos_compra_percentual", 0) or 0),
            )
        except ErroPrecificacao as exc:
            return str(exc), payload_atual
        return json.dumps(resultado, ensure_ascii=False), payload_atual

    if nome == "informar_promocao_planejada":
        if payload_atual is None:
            return (
                "Não há plano de compras no contexto ainda (nenhuma planilha foi analisada "
                "nesta conversa) — não há o que ajustar.",
                payload_atual,
            )
        payload_atualizado, mensagem = aplicar_promocao_planejada(
            payload_atual,
            sku_ou_categoria=str(entrada["sku_ou_categoria"]),
            ativar=bool(entrada["ativar"]),
        )
        return mensagem, payload_atualizado

    if nome == "consultar_skus":
        if payload_atual is None:
            return "Não há plano de compras no contexto ainda.", payload_atual
        alvos = {str(a).strip().lower() for a in (entrada.get("skus_ou_categoria") or [])}
        achados = [
            s
            for s in payload_atual.get("skus") or []
            if s.get("sku", "").lower() in alvos or (s.get("categoria") or "").lower() in alvos
        ][:20]
        if not achados:
            return "Nenhum SKU ou categoria com esse nome no plano atual.", payload_atual
        return _bloco_dados_nao_confiaveis({"skus_detalhe": achados}), payload_atual

    if nome == "informar_reforco_evento":
        if payload_atual is None:
            return "Não há plano de compras no contexto ainda — não há o que ajustar.", payload_atual
        from forecast import carregar_calendario_comercial

        try:
            multiplicador = float(entrada["multiplicador"])
        except (KeyError, TypeError, ValueError):
            return "Informe quanto a venda multiplica na data (ex.: 3).", payload_atual
        eventos = carregar_calendario_comercial(_CAMINHO_CALENDARIO)
        payload_atualizado, mensagem = aplicar_reforco_evento(
            payload_atual,
            sku_ou_categoria=str(entrada.get("sku_ou_categoria", "todos")),
            evento_nome=str(entrada.get("evento", "")),
            multiplicador=multiplicador,
            eventos=eventos,
        )
        return mensagem, payload_atualizado

    return f"Ferramenta desconhecida: {nome}", payload_atual


def _criar_cliente(timeout: float, max_retries: int | None = None):
    """Cliente da Anthropic com tempo limite e retentativas explícitos
    (ver src/config_ia.py)."""
    import anthropic

    return anthropic.Anthropic(timeout=timeout, max_retries=MAX_RETENTATIVAS_IA if max_retries is None else max_retries)


_CAMINHO_CALENDARIO = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "calendario_comercial.json"
)
MAX_MENSAGENS_HISTORICO = 12
MAX_CARACTERES_POR_MENSAGEM = 4000


def _memoria_da_loja(empresa: str | None) -> list[dict]:
    """Memória da loja (src/memoria_empresa.py); se o banco falhar, segue sem ela."""
    if not empresa:
        return []
    try:
        return memoria_empresa.listar(empresa)
    except Exception as exc:  # noqa: BLE001 — memória indisponível nunca derruba o chat
        logger.warning("Chat sem memória da loja: %s", exc)
        return []


def _historico_seguro(historico) -> list[dict]:
    """O histórico vem do navegador: só papéis user/assistant, só texto, no
    máximo as últimas 12 mensagens de até 4.000 caracteres, e começando por
    uma do usuário (auditoria independente de 10/11/2026 — ia cru e sem
    limite para a IA, aumentando custo e abrindo espaço para injeção)."""
    limpo = [
        {"role": m["role"], "content": m["content"][:MAX_CARACTERES_POR_MENSAGEM]}
        for m in (historico if isinstance(historico, list) else [])
        if isinstance(m, dict) and m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)
    ][-MAX_MENSAGENS_HISTORICO:]
    while limpo and limpo[0]["role"] != "user":
        limpo.pop(0)
    return limpo


MAX_CARACTERES_RESUMO = 800


def _resumo_do_historico_antigo(historico) -> str:
    """Item 5: além das últimas 6 trocas (12 mensagens), a IA recebe um resumo
    curto do que o usuário perguntou antes, montado em Python (sem chamada
    extra de IA). Sem números: número antigo nunca vira "fonte" para a IA."""
    validas = [
        m["content"]
        for m in (historico if isinstance(historico, list) else [])
        if isinstance(m, dict) and m.get("role") == "user" and isinstance(m.get("content"), str)
    ]
    total_validas = [
        m
        for m in (historico if isinstance(historico, list) else [])
        if isinstance(m, dict) and m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)
    ]
    antigas = len(total_validas) - MAX_MENSAGENS_HISTORICO
    if antigas <= 0:
        return ""
    perguntas_antigas = validas[: max(0, len(validas) - MAX_MENSAGENS_HISTORICO // 2)]
    topicos = []
    for texto in perguntas_antigas:
        limpo = re.sub(r"\s+", " ", re.sub(r"[0-9]", "", texto)).strip()[:100]
        if limpo:
            topicos.append(limpo)
    if not topicos:
        return ""
    resumo = "Resumo do começo desta conversa (só os assuntos; números omitidos): " + " | ".join(topicos)
    return resumo[:MAX_CARACTERES_RESUMO]


def _textos_do_historico(historico: list[dict] | None) -> list[str]:
    textos = []
    for m in historico or []:
        conteudo = m.get("content") if isinstance(m, dict) else None
        if isinstance(conteudo, str):
            textos.append(conteudo)
        elif isinstance(conteudo, list):
            textos.extend(str(b.get("text") or b.get("content") or "") for b in conteudo if isinstance(b, dict))
    return textos


def _conferir_resposta_ia(
    reply: str,
    payload: dict | None,
    mensagem: str,
    historico: list[dict] | None,
    textos_ferramentas: list[str],
    ids_recuperados: set[str] | None = None,
) -> str:
    """Item 12: confere cada número, data e SKU do texto da IA contra os
    dados calculados. Se algo não bater, o usuário recebe a versão
    determinística (montada em Python), com o motivo — nunca o texto com o
    número inventado."""
    if reply == _RESPOSTA_VAZIA_FALLBACK:
        return reply
    # Fontes confiáveis de número: a mensagem e as anteriores DO USUÁRIO e o
    # resultado das ferramentas. Respostas antigas da IA vêm do navegador e
    # não contam (dava para plantar um número nelas).
    do_usuario = [m for m in _historico_seguro(historico) if m["role"] == "user"]
    extras = [mensagem or "", *_textos_do_historico(do_usuario), *textos_ferramentas]
    # Ids de citação ([t1/memoria#1]) não são SKU nem número: conferidos à parte, abaixo.
    resultado = validar_texto(rag.sem_citacoes(reply), payload, extras)
    # Citações da base de conhecimento: só valem ids recuperados nesta mensagem.
    citacoes_invalidas = rag.validar_citacoes(reply, ids_recuperados or set())
    if resultado.ok and not citacoes_invalidas:
        return reply
    logger.warning(
        "Resposta da IA descartada: itens que não batem com os dados: %s; citações inválidas: %s",
        resultado.resumo(),
        citacoes_invalidas,
    )
    base = (
        _resumo_curto(payload)
        if payload and payload.get("skus") is not None and "total_skus_analisados" in payload
        else ""
    )
    problemas = []
    n_valores = len(resultado.numeros_invalidos) + len(resultado.skus_invalidos) + len(resultado.contradicoes)
    if n_valores:
        problemas.append(f"{n_valores} valor(es) que não batem com eles")
    if citacoes_invalidas:
        problemas.append(f"{len(citacoes_invalidas)} citação(ões) da base de conhecimento que não foram consultadas")
    return (
        f"Conferi a resposta da IA contra os seus dados e ela trouxe {' e '.join(problemas)}. "
        "Para não arriscar, mostro só a versão calculada pelo Alfred"
        + (f": {base}" if base else ". Pode reformular a pergunta?")
    )


def _resposta_sem_ia(mensagem: str, payload: dict, exc: Exception) -> tuple[str, dict[str, str], None, dict]:
    tempo = "demorou demais para responder" if "Timeout" in type(exc).__name__ else "não respondeu agora"
    reply = (
        f"A IA {tempo}, então esta resposta tem só as contas do Alfred (nada escrito pela IA): {_resumo_curto(payload)}"
    )
    documentos = _construir_documentos(payload) if _pede_analise(mensagem) else {}
    if documentos:
        reply += " Os 3 documentos abaixo foram montados normalmente, porque são calculados pelo Alfred."
    else:
        reply += " Tente a pergunta de novo em instantes."
    return reply, documentos, None, payload


def _proxima_rodada_passa_do_teto(registro_uso: dict, resposta, teto_usd: float | None) -> bool:
    """Estimativa da próxima chamada: a entrada da última (o histórico só
    cresce) + 20% e o máximo de saída. Custo desconhecido conta como passou."""
    if teto_usd is None:
        return False
    gasto = registro_uso.get("custo_estimado_usd")
    precos = PRECOS_USD_POR_MILHAO.get(registro_uso.get("modelo"))
    if gasto is None or precos is None:
        return True
    uso = getattr(resposta, "usage", None)
    entrada = int(getattr(uso, "input_tokens", 0) or 0) + int(getattr(uso, "cache_read_input_tokens", 0) or 0)
    proxima = (entrada * 1.2 * precos[0] + MAX_TOKENS_CHAT * precos[1]) / 1_000_000
    return gasto + proxima > teto_usd


_FRASES_SEM_IA = {
    "cota_diaria": "O limite diário de uso da IA desta conta foi atingido",
    "orcamento_esgotado": "O orçamento de IA do seu plano neste mês acabou",
    "disjuntor_global": "A IA está pausada para todas as contas por um limite de segurança de custo",
    "sem_redis": "A IA está desligada agora porque o controle de custo está fora do ar",
    "ia_desligada": "A IA está desligada agora pela administração do Alfred",
}


def gerar_resposta_chat(
    mensagem: str,
    payload: dict | None,
    arquivos_novos: bool,
    historico: list[dict] | None = None,
    modelo: str | None = None,
    uso: dict | None = None,
    prazo: float | None = None,
    permitir_ia: bool = True,
    empresa: str | None = None,
    modo: str | None = None,
    perfil: str | None = None,
    motivo_sem_ia: str | None = None,
    teto_custo_usd: float | None = None,
) -> tuple[str, dict[str, str], str | None, dict | None]:
    """Responde uma mensagem de chat. `payload` é o resultado já calculado
    (de planilhas recém-enviadas nesta mensagem, ou de uma análise anterior
    na mesma conversa) — pode ser None se nada foi enviado ainda.

    A decisão de gerar os 3 documentos (vendas/estoque/compras), de consultar
    o histórico por período, ou apenas responder em texto normal cabe ao
    modelo, seguindo as regras de escopo e "geração sob demanda" do
    SYSTEM_PROMPT_CHAT — nunca é disparada automaticamente só porque arquivos
    foram anexados ou porque já existe um payload no contexto. O CONTEÚDO dos
    documentos, porém, é sempre montado em Python (`_construir_documentos`) —
    o modelo só decide se e escreve a resposta de chat, nunca reescreve as
    tabelas. Isso torna a resposta bem mais rápida e barata (poucas centenas
    de tokens de saída em vez de milhares) e elimina qualquer risco de erro
    de transcrição de números.

    A IA também pode chamar `FERRAMENTAS_CHAT` (ver acima) quando precisa de
    um ajuste que o atalho determinístico (regex em api/index.py) não cobriu
    — ex.: o usuário corrigindo ou repetindo um teto de orçamento numa forma
    de fala diferente. A ferramenta sempre executa em Python
    (`_executar_ferramenta_chat`); a IA só decide qual chamar e com que
    parâmetro, nunca o resultado do cálculo.

    Retorna (reply, documentos, periodo_historico_solicitado,
    payload_atualizado). payload_atualizado é o mesmo `payload` recebido,
    a menos que alguma ferramenta tenha alterado o plano nesta resposta —
    quem chama (api/index.py) deve usar esse valor como o novo
    analysis_context, para o painel nunca ficar desalinhado com o que a
    IA acabou de dizer no chat. O terceiro valor é um dos nomes de
    `historico.PERIODOS_NOMEADOS`, ou None quando o usuário não pediu nada
    do histórico — cabe a quem chama buscar os números reais desse período
    e anexá-los à resposta, já que este módulo não tem acesso ao banco de
    histórico.
    """
    if not os.environ.get("ANTHROPIC_API_KEY"):
        reply, documentos, periodo_solicitado = _resposta_mock(mensagem, payload, arquivos_novos)
        return reply, documentos, periodo_solicitado, payload

    import anthropic

    modelo = modelo or modelo_configurado()
    if uso is not None:
        uso.clear()
        uso.update(novo_registro_uso(modelo))
    registro_uso = uso if uso is not None else novo_registro_uso(modelo)
    if not permitir_ia:
        # Orçamento de IA da conta esgotado, disjuntor global ou controle de
        # custo fora do ar (src/orcamento_ia.py): só as contas, sem IA.
        motivo = motivo_sem_ia or "cota_diaria"
        frase = _FRASES_SEM_IA.get(motivo, _FRASES_SEM_IA["cota_diaria"])
        registro_uso["ia_falhou"] = True
        registro_uso["motivo_falha"] = motivo
        if payload is None or "skus" not in payload:
            return (
                f"{frase}. Envie as planilhas para receber a análise calculada (sem texto da IA)"
                + (" ou tente amanhã." if motivo == "cota_diaria" else "."),
                {},
                None,
                payload,
            )
        reply, documentos, _, payload_ok = _resposta_sem_ia(mensagem, payload, RuntimeError("cota"))
        reply = reply.replace("A IA não respondeu agora", frase)
        return reply, documentos, None, payload_ok
    # Base de conhecimento (src/rag.py): trechos buscados a partir dos fatos
    # calculados e da pergunta, num bloco próprio; sem base, segue sem RAG.
    textos_ferramentas: list[str] = []
    busca = rag.recuperar(payload, mensagem, empresa, memoria=_memoria_da_loja(empresa))
    registro_uso["rag_trechos"] = [t.id for t in busca.trechos]
    registro_uso["rag_ms"] = round(busca.milissegundos, 2)
    registro_uso["rag_aviso"] = busca.aviso
    if busca.aviso:
        logger.warning("Chat sem base de conhecimento: %s", busca.aviso)
    ids_recuperados = {t.id for t in busca.trechos}
    textos_ferramentas.extend(t.texto for t in busca.trechos)
    conteudo_usuario = _montar_conteudo_usuario(mensagem, payload, arquivos_novos, rag.montar_bloco(busca.trechos))
    resumo_antigo = _resumo_do_historico_antigo(historico)
    mensagens = (
        [{"role": "user", "content": resumo_antigo}, {"role": "assistant", "content": "Entendido."}]
        if resumo_antigo
        else []
    )
    mensagens += _historico_seguro(historico) + [{"role": "user", "content": conteudo_usuario}]
    payload_atual = payload
    cliente = None
    plano_cliente = None
    # Modo do Alfred: muda o objetivo (prompt) e as ferramentas que a IA vê.
    modo_ativo = modos.obter(modo)
    permitidas = modo_ativo.ferramentas_permitidas()
    ferramentas = [f for f in FERRAMENTAS_CHAT if f["name"] in permitidas]
    ferramentas += ferramentas_modos.definicoes_permitidas(permitidas)

    for _ in range(MAX_RODADAS_TOOL_USE):
        # `prazo` (relógio monotônico) = fim do orçamento de tempo do pedido
        # (api/index.py). Cada chamada usa só o tempo que ainda sobra.
        plano = (
            (TIMEOUT_SEGUNDOS_CHAT, None)
            if prazo is None
            else planejar_chamada(prazo - time.monotonic(), TIMEOUT_SEGUNDOS_CHAT)
        )
        if plano is None:
            registro_uso["ia_falhou"] = True
            registro_uso["motivo_falha"] = "orcamento_de_tempo_esgotado"
            if payload_atual is None or "skus" not in payload_atual:
                return ("Não deu tempo de consultar a IA neste pedido. Pode tentar de novo?", {}, None, payload_atual)
            return _resposta_sem_ia(mensagem, payload_atual, TimeoutError())
        if cliente is None or plano != plano_cliente:
            cliente = _criar_cliente(*plano) if plano[1] is not None else _criar_cliente(plano[0])
            plano_cliente = plano
        try:
            resposta = cliente.messages.create(
                model=modelo,
                max_tokens=MAX_TOKENS_CHAT,
                system=_montar_system_chat(modo_ativo, perfil),
                messages=mensagens,
                tools=ferramentas,
            )
        except anthropic.APIError as exc:
            # IA fora do ar, lenta demais ou recusando: com dados calculados,
            # o usuário recebe a parte que é só conta (resumo + documentos,
            # todos montados em Python); sem dados, o erro sobe (502).
            registro_uso["ia_falhou"] = True
            registro_uso["motivo_falha"] = type(exc).__name__
            if payload_atual is None or "skus" not in payload_atual:
                raise
            return _resposta_sem_ia(mensagem, payload_atual, exc)
        somar_uso(registro_uso, getattr(resposta, "usage", None))

        if resposta.stop_reason == "tool_use" and _proxima_rodada_passa_do_teto(registro_uso, resposta, teto_custo_usd):
            # Teto de custo desta mensagem (reserva do orçamento, src/orcamento_ia.py):
            # mais uma rodada passaria dele, então fecha só com as contas.
            registro_uso["ia_falhou"] = True
            registro_uso["motivo_falha"] = "teto_custo_mensagem"
            if payload_atual is None or "skus" not in payload_atual:
                return _RESPOSTA_VAZIA_FALLBACK, {}, None, payload_atual
            return _resposta_sem_ia(mensagem, payload_atual, RuntimeError("teto"))

        if resposta.stop_reason != "tool_use":
            texto = "".join(bloco.text for bloco in resposta.content if bloco.type == "text").strip()
            gerar_documentos, periodo_solicitado, reply = _parsear_decisao_chat(texto)
            conferido = _conferir_resposta_ia(
                reply, payload_atual, mensagem, historico, textos_ferramentas, ids_recuperados
            )
            registro_uso["resposta_descartada_pela_conferencia"] = conferido != reply
            reply = conferido
            documentos = (
                _construir_documentos(payload_atual) if (gerar_documentos and payload_atual is not None) else {}
            )
            return reply, documentos, periodo_solicitado, payload_atual

        mensagens.append({"role": "assistant", "content": resposta.content})
        resultados: list[dict] = []
        for bloco in resposta.content:
            if bloco.type != "tool_use":
                continue
            if bloco.name not in permitidas:
                texto_resultado = f"A ferramenta {bloco.name} não faz parte do modo {modo_ativo.nome}."
            else:
                texto_resultado = ferramentas_modos.executar(
                    bloco.name, bloco.input, payload_atual, empresa, mensagem_usuario=mensagem
                )
                if texto_resultado is None:
                    texto_resultado, payload_atual = _executar_ferramenta_chat(bloco.name, bloco.input, payload_atual)
            textos_ferramentas.append(texto_resultado)
            textos_ferramentas.append(json.dumps(bloco.input, ensure_ascii=False))
            resultados.append({"type": "tool_result", "tool_use_id": bloco.id, "content": texto_resultado})
        mensagens.append({"role": "user", "content": resultados})

    # Não deveria acontecer em uso normal (MAX_RODADAS_TOOL_USE já dá folga
    # generosa) — mas se o modelo insistir em chamar ferramenta sem nunca
    # fechar com uma resposta de texto, não trava o chat em silêncio.
    return _RESPOSTA_VAZIA_FALLBACK, {}, None, payload_atual
