"""POST /api/chat — planilhas + mensagem -> análise calculada em Python + resposta da IA conferida."""

from __future__ import annotations

import os
import time
import zlib

import pandas as pd
from fastapi import APIRouter, File, Form, Header, UploadFile
from fastapi.responses import JSONResponse

import modos
import orcamento_ia
import perfis
import validador_ia
from ai_report import (
    _formatar_percentual,
    aplicar_teto_orcamento,
    construir_resposta_historico,
    detectar_teto_orcamento_percentual,
    gerar_resposta_chat,
    montar_payload,
)
from analysis import analisar_skus
from chat_logs import registrar_interacao
from config_ia import ORCAMENTO_SEGUNDOS_PEDIDO
from contexto_assinado import assinar, conferir, impressao
from fontes import FontePlanilhas
from historico import (
    HistoricoIndisponivel,
    consultar_periodo_no_banco,
    upsert_pedidos,
)
from ingest import (
    SchemaError,
    extrair_arquivos_zip,
    ler_vendas_completa,
)
from registro import registrar
from rotas.comum import (
    EVENTOS_COMERCIAIS,
    MAX_BYTES_DESCOMPACTADO,
    MAX_BYTES_POR_ARQUIVO,
    MAX_BYTES_ZIP,
    _buffer_com_nome,
    _classificar_arquivos,
    _parse_json_seguro,
    _usuario_assinante,
    _validar_uploads,
    arquivo_grande_demais,
)
from roteador_ia import escolher_modelo

router = APIRouter()


MAX_BYTES_CONTEXTO_DESCOMPRIMIDO = 60 * 1024 * 1024


def _descomprimir_contexto(bruto: bytes) -> str:
    """gzip -> texto, com teto no tamanho descomprimido (bomba de compressão
    vira "sem contexto", nunca memória esgotada)."""
    try:
        descompressor = zlib.decompressobj(16 + zlib.MAX_WBITS)
        texto = descompressor.decompress(bruto, MAX_BYTES_CONTEXTO_DESCOMPRIMIDO)
        if descompressor.unconsumed_tail:
            registrar("aviso", "contexto_comprimido_grande_demais")
            return "null"
        return texto.decode("utf-8")
    except (zlib.error, UnicodeDecodeError):
        return "null"


@router.post("/api/chat")
def chat(
    message: str = Form(""),
    files: list[UploadFile] = File(default=[]),
    history: str = Form("[]"),
    analysis_context: str = Form("null"),
    analysis_context_gz: UploadFile | None = File(default=None),
    modo_alfred: str = Form(""),
    perfil: str = Form(""),
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    # Orçamento de tempo do pedido (item 15): conta desde a chegada, inclui
    # ler as planilhas e calcular; a IA só recebe o que sobra, com margem de
    # 3 s para montar e devolver a resposta antes do maxDuration da Vercel.
    prazo_ia = time.monotonic() + ORCAMENTO_SEGUNDOS_PEDIDO - 3
    usuario = _usuario_assinante(authorization)
    # Orçamento de IA (item 3, src/orcamento_ia.py): mensagem longa demais,
    # trava de 1 chat e 1 análise por conta, cotas do plano e teto de gasto.
    if orcamento_ia.mensagem_longa(message):
        return JSONResponse(
            {"erro": orcamento_ia.texto_bloqueio("mensagem_longa"), "motivo": "mensagem_longa"}, status_code=413
        )
    arquivos_validos = [f for f in files if f is not None and f.filename]
    # Plano lido do banco uma vez; o roteador (item 5) escolhe Haiku ou o
    # modelo principal para escrever o texto (os números vêm do Python).
    plano = orcamento_ia.plano_da_conta(usuario.tenant_id)
    modelo = escolher_modelo(plano, message, bool(arquivos_validos))
    decisao = orcamento_ia.autorizar(
        usuario.tenant_id, e_analise=bool(arquivos_validos), modelo_principal=modelo, plano=plano
    )
    if decisao.resposta_bloqueio:
        orcamento_ia.encerrar(usuario.tenant_id, decisao, None, chamou_ia=False)
        return JSONResponse({"erro": decisao.resposta_bloqueio, "motivo": decisao.motivo}, status_code=429)
    uso_ia: dict = {}
    try:
        resposta = _responder(
            usuario,
            decisao,
            uso_ia,
            prazo_ia,
            message,
            arquivos_validos,
            history,
            analysis_context,
            analysis_context_gz,
            modo_alfred,
            perfil,
        )
    finally:
        orcamento_ia.encerrar(
            usuario.tenant_id, decisao, uso_ia.get("custo_estimado_usd"), chamou_ia=bool(uso_ia.get("chamadas"))
        )
        orcamento_ia.registrar_uso(usuario.tenant_id, decisao, uso_ia)
    return resposta


def _responder(
    usuario,
    decisao: orcamento_ia.Decisao,
    uso_ia: dict,
    prazo_ia: float,
    message: str,
    arquivos_validos: list[UploadFile],
    history: str,
    analysis_context: str,
    analysis_context_gz: UploadFile | None,
    modo_alfred: str,
    perfil: str,
) -> JSONResponse:
    # Perfil escolhido nesta mensagem; senão o salvo da empresa (padrão: intermediário).
    perfil_ativo = perfis.validar(perfil) or perfis.ler(usuario.tenant_id)

    historico = _parse_json_seguro(history, [])
    # A análise anterior volta do navegador: só vale se a assinatura do
    # servidor conferir (números alterados ou análise de outra empresa são
    # descartados — auditoria independente de 10/11/2026).
    if analysis_context_gz is not None:
        # O navegador manda a análise anterior comprimida (gzip): sem isso, o
        # PEDIDO de uma loja grande passa do limite de 4,5 MB da Vercel.
        analysis_context = _descomprimir_contexto(analysis_context_gz.file.read())
    contexto_recebido = _parse_json_seguro(analysis_context, None)
    impressao_contexto = impressao(analysis_context, usuario.tenant_id) if contexto_recebido is not None else None
    contexto_anterior = conferir(
        contexto_recebido, usuario.tenant_id, bruto=analysis_context, impressao_bruto=impressao_contexto
    )
    # O validador reaproveita o percurso deste mesmo objeto (item 11).
    validador_ia.associar_chave(contexto_anterior, impressao_contexto)
    contexto_descartado = contexto_recebido is not None and contexto_anterior is None
    modo = "anthropic" if os.environ.get("ANTHROPIC_API_KEY") else "mock"

    payload: dict | None = contexto_anterior
    arquivos_novos = False
    avisos_ingestao: list[str] = []

    if arquivos_validos:
        _validar_uploads(arquivos_validos)

        conteudos: dict[str, bytes] = {}
        for arquivo in arquivos_validos:
            dados = arquivo.file.read()
            nome = arquivo.filename.lower()
            if nome.endswith(".zip"):
                if len(dados) > MAX_BYTES_ZIP:
                    raise arquivo_grande_demais(arquivo.filename, MAX_BYTES_ZIP, zip_=True)
                try:
                    conteudos.update(
                        extrair_arquivos_zip(dados, MAX_BYTES_DESCOMPACTADO, limite_bytes_total=MAX_BYTES_DESCOMPACTADO)
                    )
                except SchemaError as exc:
                    return JSONResponse(
                        {
                            "reply": f"Não consegui ler o arquivo '{arquivo.filename}': {exc}",
                            "documents": [],
                            "analysis_context": contexto_anterior,
                            "modo": modo,
                        }
                    )
            else:
                if len(dados) > MAX_BYTES_POR_ARQUIVO:
                    raise arquivo_grande_demais(arquivo.filename, MAX_BYTES_POR_ARQUIVO)
                conteudos[nome] = dados

        mapeado = _classificar_arquivos(conteudos)
        faltando = {"vendas", "estoque", "fornecedores"} - mapeado.keys()
        if faltando:
            return JSONResponse(
                {
                    "reply": (
                        f"Recebi {len(arquivos_validos)} arquivo(s), mas ainda preciso identificar "
                        f"{', '.join(sorted(faltando))}. Tentei pelo nome do arquivo e pelas colunas "
                        f"de dentro, mas não bateu com o formato esperado — confira se o arquivo é "
                        f"mesmo essa planilha, ou inclua “venda”, “estoque” ou “fornecedor” no nome "
                        f"pra eu ter certeza, e envie de novo."
                    ),
                    "documents": [],
                    "analysis_context": contexto_anterior,
                    "modo": modo,
                }
            )

        try:
            dados_carregados = FontePlanilhas(
                _buffer_com_nome(mapeado["vendas"]),
                _buffer_com_nome(mapeado["estoque"]),
                _buffer_com_nome(mapeado["fornecedores"]),
            ).carregar()
        except SchemaError as exc:
            return JSONResponse(
                {
                    "reply": f"As planilhas enviadas têm um problema de formato: {exc}",
                    "documents": [],
                    "analysis_context": contexto_anterior,
                    "modo": modo,
                }
            )

        # Calcular o payload (ingest + analysis) não tem custo de IA e não gera
        # nenhum documento por si só — isso só acontece se gerar_resposta_chat,
        # abaixo, decidir que a mensagem realmente pediu uma análise.
        hoje = dados_carregados.vendas["data"].max() + pd.Timedelta(days=1)
        resultado = analisar_skus(
            dados_carregados.vendas,
            dados_carregados.estoque,
            dados_carregados.fornecedores,
            hoje=hoje,
            eventos_comerciais=EVENTOS_COMERCIAIS,
        )
        # `hoje` da análise = dia seguinte à última venda (as contas olham para
        # os dados); a idade dos dados é medida contra a data real de hoje.
        payload = montar_payload(resultado, pd.Timestamp.today().normalize())
        payload["linhas_rejeitadas"] = dados_carregados.linhas_rejeitadas
        arquivos_novos = True
        avisos_ingestao = dados_carregados.avisos

        # Histórico persistente (opcional): guarda todo pedido já visto, com
        # dedup por id_pedido, para consultas por período mais tarde (ver
        # /api/historico). Best-effort: se o Supabase não estiver configurado
        # ou a chamada falhar por qualquer motivo, a análise principal (acima)
        # já terminou e continua funcionando normalmente — isso nunca quebra
        # o chat nem é reportado como erro ao usuário.
        try:
            vendas_completa = ler_vendas_completa(_buffer_com_nome(mapeado["vendas"]))
            # Custo médio por SKU entre os fornecedores desta mesma planilha —
            # base para o dashboard estimar despesas/lucro bruto (nunca usado
            # para decidir nada sobre a venda em si). SKU sem fornecedor
            # cadastrado aqui simplesmente não entra no mapa (custo
            # desconhecido, não vira zero).
            custos_por_sku = dados_carregados.fornecedores.groupby("sku")["custo_unitario"].mean().to_dict()
            upsert_pedidos(vendas_completa, custos_por_sku=custos_por_sku, tenant_id=usuario.tenant_id)
        except HistoricoIndisponivel:
            pass
        except Exception as exc:  # noqa: BLE001 — falha aqui é registrada e nunca derruba o fluxo principal
            # Best-effort de verdade: nunca quebra o chat. Mas um "pass" cego
            # aqui é o que deixou o histórico vazio por dias sem ninguém notar
            # (ver commit da correção do bug de NaN) — ao menos loga pro
            # Vercel capturar, em vez de engolir o erro por completo.
            registrar("erro", "historico_upsert_falhou", excecao=exc, usuario=usuario.id)

    # Teto de orçamento ("no máximo 45% do faturamento"): detectado por regra
    # determinística no texto da mensagem, nunca pela IA (ver
    # ai_report.detectar_teto_orcamento_percentual). Aplicado ANTES de chamar
    # a IA e de gerar os documentos, para que a resposta do chat, o plano de
    # compras e o painel de análise mostrem sempre o mesmo plano já ajustado
    # — nunca a IA comentando um teto que o documento gerado ignora.
    teto_percentual = detectar_teto_orcamento_percentual(message)
    teto_herdado = False
    if teto_percentual is None and arquivos_novos and isinstance(contexto_anterior, dict):
        # Planilhas novas recalculam o payload do zero (ver montar_payload acima),
        # o que perderia um teto definido numa mensagem anterior da mesma conversa
        # se o usuário não o repetir agora — o usuário já reclamou exatamente desse
        # tipo de inconsistência (plano que ignora uma instrução já dada). Mantém o
        # último teto conhecido e avisa explicitamente, em vez de descartar em silêncio.
        teto_percentual = (contexto_anterior.get("financeiro") or {}).get("teto_orcamento_percentual")
        teto_herdado = teto_percentual is not None
    if teto_percentual is not None and payload is not None:
        payload = aplicar_teto_orcamento(payload, teto_percentual)
        if teto_herdado:
            avisos_ingestao.append(
                f"mantive o teto de orçamento de {_formatar_percentual(teto_percentual)}% definido antes "
                "nesta conversa, já que esta mensagem não mencionou um novo valor"
            )

    # A reserva de custo já foi feita em `chat` (orcamento_ia.autorizar); o
    # acerto com o custo real acontece lá, no finally.
    try:
        reply, documentos, periodo_solicitado, payload = gerar_resposta_chat(
            message,
            payload,
            arquivos_novos,
            historico,
            uso=uso_ia,
            prazo=prazo_ia,
            permitir_ia=decisao.liberada,
            motivo_sem_ia=decisao.motivo,
            modelo=decisao.modelo,
            teto_custo_usd=decisao.reserva_usd or None,
            empresa=usuario.tenant_id,
            modo=modo_alfred,
            perfil=perfil_ativo,
        )
    except Exception as exc:  # noqa: BLE001 — falha aqui é registrada e nunca derruba o fluxo principal
        # O detalhe vai só para o registro do servidor; o cliente recebe uma
        # mensagem clara, sem nome de exceção, chave ou endereço interno.
        # Só culpa a IA quando o erro veio dela de fato (rede, chave, limite,
        # tempo esgotado): um erro do próprio Alfred ao preparar os dados
        # aparecia como "a IA não respondeu" e escondia a causa real.
        import anthropic

        if isinstance(exc, anthropic.APIError):
            registrar("erro", "ia_falhou", excecao=exc, usuario=usuario.id)
            return JSONResponse(
                {"erro": "A inteligência artificial não respondeu agora. Tente de novo em instantes."},
                status_code=502,
            )
        registrar("erro", "chat_erro_interno", excecao=exc, usuario=usuario.id)
        return JSONResponse(
            {
                "erro": "O Alfred encontrou um erro ao preparar a análise destas planilhas (não é a IA). "
                "O detalhe ficou registrado na janela do Alfred; envie um print dela ao suporte."
            },
            status_code=500,
        )
    # payload pode ter sido atualizado aqui (ex.: a IA chamou a ferramenta
    # ajustar_teto_orcamento) — reatribuído de propósito, para o
    # analysis_context devolvido ao fim desta função (e o painel no
    # frontend) nunca ficar desalinhado com o que a IA acabou de dizer.

    # Se a IA identificou que a pergunta é sobre um período do histórico (ex.:
    # "faturamento do mês passado"), busca os números reais em Python e anexa
    # à resposta — a IA nunca vê nem inventa esses números, só sinalizou qual
    # período consultar (ver SYSTEM_PROMPT_CHAT, regra 6).
    if periodo_solicitado:
        try:
            # Item 7: a soma é feita no Postgres (metricas_periodo), sem baixar
            # o histórico inteiro da empresa.
            referencia = pd.Timestamp.now().normalize()
            resultado_periodo = consultar_periodo_no_banco(usuario.tenant_id, periodo_solicitado, referencia)
            if not resultado_periodo["n_pedidos_total"]:
                reply += (
                    "\n\n_Não há pedidos salvos nesse período — envie as planilhas pelo "
                    "chat ao menos uma vez para começar a acumular dados de períodos "
                    "anteriores._"
                )
            else:
                reply += "\n\n" + construir_resposta_historico(resultado_periodo)
        except HistoricoIndisponivel:
            reply += (
                "\n\n_Consulta ao histórico por período ainda não está configurada neste "
                "ambiente (requer SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY)._"
            )

    if decisao.aviso:
        reply += f"\n\n_{decisao.aviso}_"

    if contexto_descartado and not arquivos_novos:
        reply += (
            "\n\n_A análise anterior guardada neste navegador não pôde ser conferida (foi alterada, é de "
            "outra conta ou o Alfred foi reiniciado) e não foi usada. Envie as planilhas de novo._"
        )

    if avisos_ingestao:
        nota = (
            "_Observação: para ler suas planilhas, assumi automaticamente: "
            + "; ".join(a.rstrip(".") for a in avisos_ingestao)
            + "._"
        )
        reply = f"{reply}\n\n{nota}"

    # Registro leve de USO do chat — só metadados (modo, se gerou documento,
    # período consultado), nunca a mensagem nem a resposta em si (ver
    # src/chat_logs.py). Best-effort: nunca deve impedir a resposta de
    # chegar ao usuário.
    try:
        registrar_interacao(
            modo=modo,
            gerou_documentos=bool(documentos),
            periodo_historico_solicitado=periodo_solicitado,
            teve_analise_contexto=payload is not None,
            tenant_id=usuario.tenant_id,
        )
    except HistoricoIndisponivel:
        pass
    except Exception as exc:  # noqa: BLE001 — falha aqui é registrada e nunca derruba o fluxo principal
        registrar("aviso", "chat_logs_falhou", excecao=exc, usuario=usuario.id)

    # Tokens e custo estimado desta execução (item 14): no registro do
    # servidor e na resposta, para o dono acompanhar o gasto por relatório.
    if uso_ia:
        registrar("info", "uso_ia", usuario=usuario.id, **uso_ia)

    corpo = {
        "reply": reply,
        "documents": [{"name": nome, "content": conteudo} for nome, conteudo in documentos.items()],
        "modo": modo,
        "modo_alfred": modos.obter(modo_alfred).id,
        "perfil": perfil_ativo,
        "uso_ia": uso_ia or None,
    }
    # Contexto que chegou conferido e não mudou (as ferramentas da IA
    # trabalham sobre uma cópia): não volta na resposta (item 11). O navegador
    # mantém o que já tem (index.html só troca o contexto quando o campo vem),
    # e a assinatura recebida continua valendo. Devolver e reassinar ~4 MB
    # numa loja de 1.000 SKUs custava CPU a cada mensagem. Se algo o alterasse
    # no lugar, a assinatura antiga não conferiria na volta: o contexto seria
    # descartado, nunca aceito (falha fechada). Contexto novo, ou descartado
    # (None), sempre volta.
    if payload is None or payload is not contexto_anterior:
        corpo["analysis_context"] = payload if payload is None else assinar(payload, usuario.tenant_id)
    return JSONResponse(corpo)
