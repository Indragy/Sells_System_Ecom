"""
Registro das decisões do comprador sobre as sugestões do Alfred (Parte 3 da
Fase 2) — cada sugestão (snapshot do contexto no momento da análise) é
guardada junto com o que o comprador de fato decidiu, para virar base de
avaliação, alimentar RAG e, no futuro, justificar fine-tuning. Nenhum número
aqui é recomputado: tudo que entra já foi calculado por `analysis.py`/
`forecast.py`; este módulo só grava, lê e agrega.

Diferente do padrão best-effort de `historico.py`/`chat_logs.py` (que o
*chamador* decide engolir, ex.: logging de uso do chat), aqui o contrato é o
inverso: `registrar_decisoes` levanta `HistoricoIndisponivel` (reaproveitada
de `historico.py`, mesmo significado) quando o Supabase não está
configurado/disponível, e quem chama (api/index.py) devolve esse erro
explicitamente ao cliente — nunca finge sucesso. O frontend guarda a decisão
em `localStorage` e tenta reenviar na próxima interação (mesmo mecanismo já
usado para persistir a conversa, ver `public/index.html`), para a sugestão
nunca se perder silenciosamente.

Privacidade: nenhuma coluna aqui guarda dado pessoal de cliente final —
`decidido_por` é só um identificador de quem decidiu (ex.: nome de usuário
interno), nunca nome/CPF/endereço de cliente. `tenant_id` existe desde já
(default "default") para o Alfred virar multi-tenant sem precisar de uma
migration de retrofit, mesmo com um único cliente hoje.
"""

from __future__ import annotations

import csv
import io
import json
from dataclasses import dataclass

import pandas as pd

import auditoria
from analysis import reconstruir_estoque_retroativo
from historico import HistoricoIndisponivel, _obter_client

TABELA_DECISOES = "decisoes_compra"

DECISOES_VALIDAS = {"aceitou", "ajustou", "recusou", "adiou"}

# Lista fechada de motivos (ver plano da Fase 2, item 3.1) — o comprador
# escolhe um destes; "outro" + comentário livre cobre o resto. Mantida aqui
# (não no banco) porque é a mesma lista que a interface mostra como opções,
# nunca um texto livre que o painel de aprendizado teria que adivinhar como
# agrupar.
MOTIVOS_DECISAO_VALIDOS = {
    "preco",
    "prazo",
    "fornecedor",
    "orcamento",
    "promocao_planejada",
    "demanda_diferente_da_prevista",
    "outro",
}

CAMPOS_OBRIGATORIOS_DECISAO = ("analise_id", "sku", "decisao")

# Campos do snapshot (contexto da sugestão no momento da análise) e da
# decisão em si — gravados como vieram, nunca recalculados aqui. Qualquer
# chave fora desta lista em `decisao` (ver `registrar_decisoes`) é
# ignorada, para um payload com campos extras do frontend nunca quebrar o
# insert por coluna desconhecida.
CAMPOS_DECISAO_COMPRA = (
    "tenant_id",
    "analise_id",
    "versao_codigo",
    "versao_metodo_previsao",
    "sku",
    "categoria",
    "canal",
    "deposito",
    "estoque_atual",
    "previsao_demanda_diaria",
    "cobertura_dias",
    "lead_time_dias",
    "fornecedor_sugerido",
    "quantidade_sugerida",
    "urgencia",
    "fatores_previsao",
    "decisao",
    "quantidade_final",
    "fornecedor_final",
    "motivo",
    "comentario",
    "decidido_por",
)


class DecisaoInvalida(ValueError):
    """Uma decisão enviada não tem os campos mínimos, ou tem um valor fora
    da lista fechada (`decisao`/`motivo`) — nunca gravada no banco."""


@dataclass
class ResultadoRegistroDecisoes:
    linhas_recebidas: int
    linhas_gravadas: int


def _validar_decisao(decisao: dict) -> None:
    faltando = [campo for campo in CAMPOS_OBRIGATORIOS_DECISAO if not decisao.get(campo)]
    if faltando:
        raise DecisaoInvalida(f"Campos obrigatórios ausentes: {', '.join(faltando)}.")
    if decisao["decisao"] not in DECISOES_VALIDAS:
        raise DecisaoInvalida(f"'decisao' deve ser um de {sorted(DECISOES_VALIDAS)}, recebido: '{decisao['decisao']}'.")
    motivo = decisao.get("motivo")
    if motivo and motivo not in MOTIVOS_DECISAO_VALIDOS:
        raise DecisaoInvalida(f"'motivo' deve ser um de {sorted(MOTIVOS_DECISAO_VALIDOS)}, recebido: '{motivo}'.")


def _preparar_registro(decisao: dict, tenant_id: str) -> dict:
    _validar_decisao(decisao)
    registro = {campo: decisao.get(campo) for campo in CAMPOS_DECISAO_COMPRA}
    # Sempre o tenant do usuário autenticado — nunca o que veio no corpo da
    # requisição (o navegador poderia mandar o tenant de outra empresa).
    registro["tenant_id"] = tenant_id
    return registro


def registrar_decisoes(decisoes: list[dict], *, tenant_id: str) -> ResultadoRegistroDecisoes:
    """Grava uma ou mais decisões do comprador na tabela `decisoes_compra`.

    Levanta `HistoricoIndisponivel` se o Supabase não estiver configurado, e
    `DecisaoInvalida` se algum item da lista não tiver os campos mínimos
    (`analise_id`, `sku`, `decisao`) ou tiver `decisao`/`motivo` fora da
    lista fechada — em qualquer um dos dois casos, NADA é gravado (tudo ou
    nada: uma decisão invalida não deve fazer as outras do mesmo lote
    silenciosamente desaparecerem nem a sugestão ficar "meio registrada")."""
    client = _obter_client()
    if client is None:
        raise HistoricoIndisponivel(
            "Registro de decisões não configurado: defina SUPABASE_URL e "
            "SUPABASE_SERVICE_ROLE_KEY nas variáveis de ambiente para ativar esse "
            "recurso."
        )

    if not decisoes:
        return ResultadoRegistroDecisoes(linhas_recebidas=0, linhas_gravadas=0)

    registros = [_preparar_registro(decisao, tenant_id) for decisao in decisoes]
    client.table(TABELA_DECISOES).insert(registros).execute()
    auditoria.registrar_acao(tenant_id, "decisoes_registradas", detalhes={"quantidade": len(registros)})

    return ResultadoRegistroDecisoes(linhas_recebidas=len(decisoes), linhas_gravadas=len(registros))


# ---------------------------------------------------------------------------
# Fechamento do ciclo (3.4): resultado real (vendeu/rompeu/sobrou) por
# decisão, depois do período de cobertura. A conta em si é pura Python,
# testável sem Supabase (mesma separação de historico.py entre agregação e
# persistência) — só reaproveita a MESMA limitação já documentada em
# backtest.py: sem snapshot diário de estoque, "rompeu" é uma reconstrução
# retroativa a partir do estoque ATUAL (lido no fechamento), não um fato
# medido dia a dia.
# ---------------------------------------------------------------------------


def calcular_resultados_decisoes(
    decisoes_abertas: list[dict],
    vendas_historico: pd.DataFrame,
    estoque_atual_por_sku: dict[str, float],
    hoje: pd.Timestamp,
) -> list[dict]:
    """Para cada decisão sem resultado ainda (`resultado_calculado_em` nulo),
    calcula quanto vendeu, se rompeu e quanto sobrou entre `criado_em` da
    decisão e `hoje`, usando a venda já registrada e o estoque atual (lido
    agora, única âncora real — mesma limitação do backtest). Decisões cujo
    SKU não está em `estoque_atual_por_sku` (produto fora do upload mais
    recente) são deixadas de fora, sem erro — fecham numa próxima rodada.

    Função pura (sem I/O): devolve só os campos a atualizar, por `id`; quem
    chama (`fechar_resultado_decisoes`) grava no Supabase."""
    agora = pd.Timestamp.now(tz="UTC").isoformat()
    resultados = []

    for decisao in decisoes_abertas:
        sku = decisao.get("sku")
        if sku is None or sku not in estoque_atual_por_sku:
            continue

        criado_em = pd.Timestamp(decisao["criado_em"])
        if criado_em.tzinfo is not None:
            criado_em = criado_em.tz_localize(None)
        inicio = criado_em.normalize()
        fim = pd.Timestamp(hoje).normalize()
        if fim <= inicio:
            continue

        dias_janela = pd.date_range(inicio, fim - pd.Timedelta(days=1), freq="D")
        vendas_sku = vendas_historico[
            (vendas_historico["sku"] == sku) & (vendas_historico["data"] >= inicio) & (vendas_historico["data"] < fim)
        ]
        vendas_diarias = (
            vendas_sku.groupby(vendas_sku["data"].dt.normalize())["quantidade"]
            .sum()
            .reindex(dias_janela, fill_value=0.0)
            .astype("float64")
        )

        vendeu_qtd = float(vendas_diarias.sum())
        estoque_atual = float(estoque_atual_por_sku[sku])
        estoque_reconstruido = reconstruir_estoque_retroativo(vendas_diarias, estoque_atual)
        rompeu = bool((estoque_reconstruido <= 0).any())
        sobrou_qtd = estoque_atual if not rompeu else 0.0

        resultados.append(
            {
                "id": decisao["id"],
                "resultado_calculado_em": agora,
                "resultado_vendeu_qtd": vendeu_qtd,
                "resultado_rompeu": rompeu,
                "resultado_sobrou_qtd": sobrou_qtd,
            }
        )

    return resultados


@dataclass
class ResultadoFechamento:
    decisoes_avaliadas: int
    decisoes_atualizadas: int


def fechar_resultado_decisoes(
    vendas_historico: pd.DataFrame,
    estoque_atual_por_sku: dict[str, float],
    hoje: pd.Timestamp,
    periodo_minimo_dias: int = 1,
    *,
    tenant_id: str,
) -> ResultadoFechamento:
    """Busca decisões ainda sem resultado (gravadas há pelo menos
    `periodo_minimo_dias`), calcula o resultado real de cada uma (ver
    `calcular_resultados_decisoes`) e grava de volta. Levanta
    `HistoricoIndisponivel` se o Supabase não estiver configurado."""
    client = _obter_client()
    if client is None:
        raise HistoricoIndisponivel(
            "Fechamento de resultado não configurado: defina SUPABASE_URL e "
            "SUPABASE_SERVICE_ROLE_KEY nas variáveis de ambiente."
        )

    limite = (pd.Timestamp(hoje) - pd.Timedelta(days=periodo_minimo_dias)).isoformat()
    resposta = (
        client.table(TABELA_DECISOES)
        .select("id, sku, criado_em")
        .eq("tenant_id", tenant_id)
        .is_("resultado_calculado_em", "null")
        .lte("criado_em", limite)
        .execute()
    )
    decisoes_abertas = resposta.data or []

    resultados = calcular_resultados_decisoes(decisoes_abertas, vendas_historico, estoque_atual_por_sku, hoje)
    if resultados:
        # Item 7: uma só ida ao banco para todas (antes: 1 UPDATE por decisão).
        # A função filtra pelo tenant: id de outra empresa não é tocado.
        client.rpc("fechar_decisoes_em_lote", {"p_tenant": tenant_id, "p_resultados": resultados}).execute()
        auditoria.registrar_acao(tenant_id, "decisoes_fechadas", detalhes={"quantidade": len(resultados)})

    return ResultadoFechamento(decisoes_avaliadas=len(decisoes_abertas), decisoes_atualizadas=len(resultados))


# ---------------------------------------------------------------------------
# Painel de aprendizado (3.5): taxa de aceitação por motivo/categoria, e
# onde o comprador mais corrige o Alfred — tudo agregação pura sobre o que
# já está gravado, nunca um número novo inventado.
# ---------------------------------------------------------------------------


def _agregar_painel(linhas: list[dict]) -> dict:
    total = len(linhas)
    if total == 0:
        return {
            "total_decisoes": 0,
            "taxa_aceitacao_geral": None,
            "por_categoria": [],
            "por_motivo": [],
            "erro_previsao_realizado": [],
        }

    aceitas = sum(1 for linha in linhas if linha.get("decisao") == "aceitou")

    por_categoria_contagem: dict[str, dict[str, int]] = {}
    for linha in linhas:
        categoria = linha.get("categoria") or "Sem categoria"
        bucket = por_categoria_contagem.setdefault(categoria, {"total": 0, "aceitas": 0})
        bucket["total"] += 1
        if linha.get("decisao") == "aceitou":
            bucket["aceitas"] += 1
    por_categoria = [
        {
            "categoria": categoria,
            "total_decisoes": dados["total"],
            "taxa_aceitacao": dados["aceitas"] / dados["total"] if dados["total"] else None,
        }
        for categoria, dados in sorted(por_categoria_contagem.items(), key=lambda item: item[1]["total"], reverse=True)
    ]

    por_motivo_contagem: dict[str, int] = {}
    for linha in linhas:
        if linha.get("decisao") == "aceitou":
            continue  # motivo só é relevante quando o comprador se desviou da sugestão
        motivo = linha.get("motivo") or "sem_motivo_informado"
        por_motivo_contagem[motivo] = por_motivo_contagem.get(motivo, 0) + 1
    total_desvios = sum(por_motivo_contagem.values())
    por_motivo = [
        {
            "motivo": motivo,
            "contagem": contagem,
            "percentual_dos_desvios": contagem / total_desvios if total_desvios else None,
        }
        for motivo, contagem in sorted(por_motivo_contagem.items(), key=lambda item: item[1], reverse=True)
    ]

    # Erro de previsão realizado: só para decisões já fechadas (3.4), compara
    # a previsão (previsao_demanda_diaria x dias até o fechamento) com o que
    # de fato vendeu — separado por decisão aceita vs. corrigida, para
    # mostrar onde o Alfred mais erra quando o comprador discorda dele.
    grupos_erro: dict[str, list[float]] = {"aceitou": [], "corrigiu": []}
    for linha in linhas:
        if linha.get("resultado_calculado_em") is None:
            continue
        previsao_diaria = linha.get("previsao_demanda_diaria")
        vendeu = linha.get("resultado_vendeu_qtd")
        criado_em = linha.get("criado_em")
        calculado_em = linha.get("resultado_calculado_em")
        if previsao_diaria is None or vendeu is None or not criado_em or not calculado_em:
            continue
        dias = max((pd.Timestamp(calculado_em) - pd.Timestamp(criado_em)).days, 1)
        previsao_total = float(previsao_diaria) * dias
        if previsao_total <= 0 and vendeu <= 0:
            continue
        erro_absoluto_percentual = abs(previsao_total - vendeu) / max(previsao_total, vendeu, 1.0)
        grupo = "aceitou" if linha.get("decisao") == "aceitou" else "corrigiu"
        grupos_erro[grupo].append(erro_absoluto_percentual)

    erro_previsao_realizado = [
        {
            "grupo": grupo,
            "n_decisoes_fechadas": len(valores),
            "erro_medio_percentual": (sum(valores) / len(valores)) if valores else None,
        }
        for grupo, valores in grupos_erro.items()
    ]

    return {
        "total_decisoes": total,
        "taxa_aceitacao_geral": aceitas / total,
        "por_categoria": por_categoria,
        "por_motivo": por_motivo,
        "erro_previsao_realizado": erro_previsao_realizado,
    }


def obter_painel_aprendizado(*, tenant_id: str) -> dict:
    """Painel simples de aprendizado (ver plano da Fase 2, item 3.5): taxa
    de aceitação por categoria e por motivo, e o erro de previsão realizado
    nas decisões já fechadas, separado entre quem aceitou e quem corrigiu o
    Alfred — para sinalizar onde o modelo mais erra segundo o comprador.
    Levanta `HistoricoIndisponivel` se o Supabase não estiver configurado."""
    client = _obter_client()
    if client is None:
        raise HistoricoIndisponivel(
            "Painel de aprendizado não disponível: defina SUPABASE_URL e "
            "SUPABASE_SERVICE_ROLE_KEY nas variáveis de ambiente."
        )

    resposta = (
        client.table(TABELA_DECISOES)
        .select(
            "decisao, categoria, motivo, previsao_demanda_diaria, criado_em, "
            "resultado_calculado_em, resultado_vendeu_qtd"
        )
        .eq("tenant_id", tenant_id)
        .execute()
    )
    return _agregar_painel(resposta.data or [])


# ---------------------------------------------------------------------------
# Exportação read-only (3.6): formato pronto para um dataset de avaliação ou
# indexação em RAG futura — nenhum treinamento acontece aqui, só o dump.
# ---------------------------------------------------------------------------


def _buscar_todas_decisoes(client, tenant_id: str) -> list[dict]:
    registros: list[dict] = []
    tamanho_pagina = 1000
    inicio = 0
    while True:
        resposta = (
            client.table(TABELA_DECISOES)
            .select("*")
            .eq("tenant_id", tenant_id)
            .range(inicio, inicio + tamanho_pagina - 1)
            .execute()
        )
        pagina = resposta.data or []
        registros.extend(pagina)
        if len(pagina) < tamanho_pagina:
            break
        inicio += tamanho_pagina
    return registros


def aprender_padroes(*, tenant_id: str) -> list[dict]:
    """Recalcula a memória aprendida da empresa (quanto o comprador corrige
    as sugestões, por categoria) a partir de todas as decisões gravadas."""
    client = _obter_client()
    if client is None:
        return []
    import memoria_empresa

    return memoria_empresa.aprender_com_decisoes(tenant_id, _buscar_todas_decisoes(client, tenant_id))


def exportar_decisoes_jsonl(*, tenant_id: str) -> bytes:
    """Dump de toda a tabela `decisoes_compra` em JSONL (um registro por
    linha) — formato pronto para um dataset de avaliação ou indexação em
    RAG futura. Read-only: nenhum treinamento, nenhum fine-tuning aqui."""
    client = _obter_client()
    if client is None:
        raise HistoricoIndisponivel(
            "Exportação de decisões não disponível: defina SUPABASE_URL e "
            "SUPABASE_SERVICE_ROLE_KEY nas variáveis de ambiente."
        )
    linhas = _buscar_todas_decisoes(client, tenant_id)
    buffer = io.StringIO()
    for linha in linhas:
        buffer.write(json.dumps(linha, ensure_ascii=False, default=str))
        buffer.write("\n")
    return buffer.getvalue().encode("utf-8")


def exportar_decisoes_csv(*, tenant_id: str) -> bytes:
    """Mesmo dump de `exportar_decisoes_jsonl`, em CSV (colunas da tabela
    `decisoes_compra`) — `fatores_previsao` (jsonb) vai serializado como
    texto JSON numa única célula."""
    client = _obter_client()
    if client is None:
        raise HistoricoIndisponivel(
            "Exportação de decisões não disponível: defina SUPABASE_URL e "
            "SUPABASE_SERVICE_ROLE_KEY nas variáveis de ambiente."
        )
    linhas = _buscar_todas_decisoes(client, tenant_id)
    if not linhas:
        return b""

    colunas = list(linhas[0].keys())
    buffer = io.StringIO()
    escritor = csv.DictWriter(buffer, fieldnames=colunas)
    escritor.writeheader()
    for linha in linhas:
        linha_serializada = dict(linha)
        if isinstance(linha_serializada.get("fatores_previsao"), (dict, list)):
            linha_serializada["fatores_previsao"] = json.dumps(
                linha_serializada["fatores_previsao"], ensure_ascii=False
            )
        escritor.writerow(linha_serializada)
    return buffer.getvalue().encode("utf-8-sig")
