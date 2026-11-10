"""
API serverless (Vercel) que expõe o pipeline de compras via um chat.

Endpoints:
  GET  /              -> serve a página de chat (public/index.html)
  GET  /dashboard      -> serve o dashboard do banco de dados (public/dashboard.html)
  GET  /api/health     -> healthcheck simples
  POST /api/chat       -> mensagem de chat, com ou sem as 3 planilhas anexadas
  POST /api/backtest    -> estima R$ evitado em ruptura/excesso (src/backtest.py)
  POST /api/backtest-comparativo -> compara baseline (média móvel) x previsão nova em janela deslizante
  POST /api/exportar    -> exporta um documento/plano de compras em PDF, XLSX ou CSV
  GET  /api/report      -> (compatibilidade) gera o relatório único de src/main.py
  GET  /api/historico[/{periodo}] -> consulta o histórico persistente de pedidos
  GET  /api/dashboard   -> métricas agregadas (histórico de pedidos + uso do chat) para o dashboard
  POST /api/decisoes    -> registra a decisão do comprador sobre sugestões do Alfred
  POST /api/decisoes/resultado -> fecha o ciclo (vendeu/rompeu/sobrou) das decisões já registradas
  GET  /api/decisoes/painel    -> painel de aprendizado (taxa de aceitação, erro de previsão realizado)

Nenhum cálculo numérico vive aqui: este arquivo só orquestra os módulos de
/src (ingest, analysis, ai_report). O sistema continua apenas recomendando
compras — nada aqui executa uma compra de verdade.

Segurança:
  - A ANTHROPIC_API_KEY só é lida de variável de ambiente no servidor; nunca
    é enviada, logada ou exposta ao navegador.
  - Uploads são validados por extensão, tamanho e quantidade antes de
    tocarem em pandas; nada é gravado em disco (tudo em memória).
  - Toda rota de dados exige login (Supabase Auth, ver src/auth.py) e só
    enxerga os dados da empresa do usuário (tenant_id). Em produção o app
    se recusa a subir sem as chaves do Supabase configuradas.
  - Erros inesperados nunca retornam o traceback ao cliente.
"""

from __future__ import annotations

import html
import io
import json
import os
import re
import sys
import time
from pathlib import Path

import pandas as pd
from fastapi import Body, FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response, StreamingResponse

ROOT_DIR = Path(__file__).resolve().parent.parent
PUBLIC_DIR = ROOT_DIR / "public"
sys.path.insert(0, str(ROOT_DIR / "src"))

from ai_report import (  # noqa: E402
    _construir_doc_backtest,
    _construir_doc_backtest_comparativo,
    _formatar_percentual,
    aplicar_teto_orcamento,
    construir_resposta_historico,
    detectar_teto_orcamento_percentual,
    gerar_relatorio_markdown,
    gerar_resposta_chat,
    montar_payload,
    montar_payload_backtest,
    montar_payload_backtest_comparativo,
)
from analysis import analisar_skus  # noqa: E402
from assinatura import (  # noqa: E402
    AssinaturaIndisponivel,
    WebhookInvalido,
    acesso_liberado,
    criar_checkout,
    criar_portal,
    processar_webhook,
    resumo_publico,
)
from auth import (  # noqa: E402
    AuthIndisponivel,
    NaoAutenticado,
    Usuario,
    config_publica,
    esquecer_token,
    obter_usuario,
)
from backtest import executar_backtest, executar_backtest_comparativo  # noqa: E402
from chat_logs import obter_estatisticas, registrar_interacao  # noqa: E402
from config_ia import ORCAMENTO_SEGUNDOS_PEDIDO  # noqa: E402
from conta import (  # noqa: E402
    VARIAVEIS_EMPRESA,
    excluir_conta,
    exportar_dados,
    renderizar_pagina_legal,
)
from decisoes import (  # noqa: E402
    DecisaoInvalida,
    fechar_resultado_decisoes,
    obter_painel_aprendizado,
    registrar_decisoes,
)
from exportacao import (  # noqa: E402
    gerar_csv_backtest_comparativo,
    gerar_csv_plano_compras,
    gerar_pdf_documento,
    gerar_xlsx_backtest_comparativo,
    gerar_xlsx_plano_compras,
)
from forecast import carregar_calendario_comercial  # noqa: E402
from historico import (  # noqa: E402
    HistoricoIndisponivel,
    buscar_historico_completo,
    calcular_metricas_periodo,
    consultar_periodo,
    filtrar_por_data,
    listar_periodos_disponiveis,
    serie_mensal,
    upsert_pedidos,
)
from ingest import (  # noqa: E402
    SchemaError,
    carregar_dados,
    extrair_arquivos_zip,
    identificar_planilha_por_conteudo,
    ler_vendas_completa,
)
from protecao import instalar as instalar_protecao  # noqa: E402
from registro import registrar  # noqa: E402

# Calendário comercial (Fase 2, item 1.5): lido uma única vez na importação
# do módulo, igual a `ai_report._carregar_conhecimento_dominio` — arquivo
# ausente/ilegível devolve lista vazia (ver `forecast.carregar_calendario_comercial`),
# nunca quebra o cold start. Editável pelo cliente em data/calendario_comercial.json;
# o fator de cada evento é sempre calculado do histórico de vendas, nunca
# hardcoded aqui.
EVENTOS_COMERCIAIS = carregar_calendario_comercial(ROOT_DIR / "data" / "calendario_comercial.json")


def _validar_configuracao_producao() -> None:
    """Em produção (VERCEL_ENV=production, variável que o próprio Vercel
    injeta automaticamente) o Alfred só sobe com login de verdade
    configurado (Supabase Auth, ver src/auth.py) e com o banco onde cada
    empresa tem os próprios dados. Sem isso, levanta RuntimeError para o
    cold start da function falhar (toda requisição vira 500) até as
    variáveis serem configuradas — nunca um sistema aberto em produção.

    Fora de produção (desenvolvimento local, testes), a mesma ausência só
    gera um aviso e todas as requisições viram o usuário local
    `auth.USUARIO_DEV`.
    """
    em_producao = os.environ.get("VERCEL_ENV") == "production"
    faltando = [
        nome
        for nome in (
            "SUPABASE_URL",
            "SUPABASE_ANON_KEY",
            "SUPABASE_SERVICE_ROLE_KEY",
            "STRIPE_SECRET_KEY",
            "STRIPE_PRICE_ID",
            "STRIPE_WEBHOOK_SECRET",
            # Dados da empresa nos Termos e na Política de Privacidade (LGPD).
            *VARIAVEIS_EMPRESA.values(),
        )
        if not os.environ.get(nome)
    ]
    if not faltando:
        return
    if em_producao:
        raise RuntimeError(
            f"Variáveis ausentes em produção: {', '.join(faltando)} — recusando subir "
            "sem login de clientes (Supabase Auth), banco por empresa e cobrança (Stripe). Configure-as "
            "no projeto Vercel (Settings → Environment Variables) antes de fazer deploy."
        )
    registrar(
        "aviso",
        "configuracao_incompleta",
        faltando=faltando,
        efeito="neste ambiente o que depende delas fica desligado (login, cobrança e/ou páginas legais)",
    )


_validar_configuracao_producao()

app = FastAPI(title="Alfred - API")
instalar_protecao(app, PUBLIC_DIR)

MAX_ARQUIVOS = 3
MAX_BYTES_POR_ARQUIVO = 2 * 1024 * 1024  # 2MB é bastante folga para estas planilhas
MAX_BYTES_ZIP = 8 * 1024 * 1024  # um .zip pode embutir as 3 planilhas juntas
EXTENSOES_ACEITAS = (".csv", ".xlsx", ".xls", ".zip")


@app.get("/", response_class=HTMLResponse)
def inicio(request: Request) -> HTMLResponse:
    # Toda requisição (página e API) passa por esta função no Vercel; a
    # própria FastAPI decide, pelo path, se serve a página ou os endpoints
    # abaixo. Isso evita misturar builds de função Python com build estático
    # no mesmo vercel.json (combinação não suportada pelo Vercel).
    # "/" é a página de apresentação; o app em si fica em /app.
    pagina = (PUBLIC_DIR / "inicio.html").read_text(encoding="utf-8")
    return HTMLResponse(pagina.replace("{{URL_PUBLICA}}", html.escape(_url_publica(request))))


@app.get("/app")
def home() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "index.html")


@app.get("/ajuda", response_class=HTMLResponse)
def ajuda() -> HTMLResponse:
    return HTMLResponse(renderizar_pagina_legal("ajuda", PUBLIC_DIR))


_MODELOS = {"vendas.csv", "estoque.csv", "fornecedores.csv"}


@app.get("/modelos/{nome}")
def modelo_planilha(nome: str) -> FileResponse:
    if nome not in _MODELOS:  # lista fechada: nunca serve outro arquivo do disco
        raise HTTPException(status_code=404)
    return FileResponse(
        PUBLIC_DIR / "modelos" / nome,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="modelo-{nome}"'},
    )


@app.get("/og.png")
def imagem_compartilhamento() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "og.png", media_type="image/png")


@app.get("/robots.txt", response_class=Response)
def robots(request: Request) -> Response:
    base = _url_publica(request)
    conteudo = (
        f"User-agent: *\nAllow: /\nDisallow: /api/\nDisallow: /app\nDisallow: /dashboard\nSitemap: {base}/sitemap.xml\n"
    )
    return Response(conteudo, media_type="text/plain")


@app.get("/sitemap.xml", response_class=Response)
def sitemap(request: Request) -> Response:
    base = html.escape(_url_publica(request))
    urls = "".join(f"<url><loc>{base}{caminho}</loc></url>" for caminho in ("/", "/ajuda", "/termos", "/privacidade"))
    conteudo = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>'
    return Response(conteudo, media_type="application/xml")


@app.get("/dashboard")
def dashboard_page() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "dashboard.html")


@app.get("/manifest.json")
def manifest() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "manifest.json", media_type="application/manifest+json")


@app.get("/auth.js")
def auth_js() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "auth.js", media_type="application/javascript")


@app.get("/sw.js")
def service_worker() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "sw.js", media_type="application/javascript")


@app.get("/icon-192.png")
def icon_192() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "icon-192.png", media_type="image/png")


@app.get("/icon-512.png")
def icon_512() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "icon-512.png", media_type="image/png")


@app.get("/icon-maskable-512.png")
def icon_maskable_512() -> FileResponse:
    return FileResponse(PUBLIC_DIR / "icon-maskable-512.png", media_type="image/png")


@app.get("/api/config")
def config() -> dict:
    """Configuração pública para o navegador: se há login e como falar com o
    Supabase Auth (URL + chave anon, que é pública por definição)."""
    return config_publica()


@app.post("/api/logout")
def logout(authorization: str | None = Header(default=None)) -> dict:
    """O logout de verdade (revogar a sessão) é feito pelo navegador no
    Supabase Auth; aqui só esquecemos o token do cache local de validação,
    para ele parar de valer neste servidor imediatamente."""
    esquecer_token(authorization)
    return {"ok": True}


@app.get("/termos", response_class=HTMLResponse)
def termos() -> HTMLResponse:
    return HTMLResponse(renderizar_pagina_legal("termos", PUBLIC_DIR))


@app.get("/privacidade", response_class=HTMLResponse)
def privacidade() -> HTMLResponse:
    return HTMLResponse(renderizar_pagina_legal("privacidade", PUBLIC_DIR))


@app.get("/api/conta/exportar")
def conta_exportar(authorization: str | None = Header(default=None)) -> Response:
    """Portabilidade/acesso (LGPD art. 18): todos os dados da empresa do
    usuário num JSON. Só exige login — não depende de assinatura ativa."""
    usuario = _usuario_autenticado(authorization)
    try:
        conteudo = exportar_dados(usuario)
    except HistoricoIndisponivel as exc:
        raise _indisponivel(exc) from exc
    return Response(
        content=conteudo,
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="alfred-meus-dados.json"'},
    )


@app.post("/api/conta/excluir")
def conta_excluir(corpo: dict = Body(default={}), authorization: str | None = Header(default=None)) -> dict:
    """Eliminação (LGPD art. 18): apaga todos os dados da empresa, cancela a
    assinatura e remove o login. Exige {"confirmacao": "EXCLUIR"}."""
    usuario = _usuario_autenticado(authorization)
    if (corpo or {}).get("confirmacao") != "EXCLUIR":
        raise HTTPException(status_code=400, detail='Para excluir a conta, envie {"confirmacao": "EXCLUIR"}.')
    try:
        resultado = excluir_conta(usuario)
    except HistoricoIndisponivel as exc:
        raise _indisponivel(exc) from exc
    except Exception as exc:
        registrar("erro", "excluir_conta_falhou", excecao=exc, usuario=usuario.id)
        raise HTTPException(
            status_code=503, detail="Não consegui concluir a exclusão agora. Nada foi cobrado; tente de novo."
        ) from exc
    esquecer_token(authorization)
    return resultado


@app.get("/api/assinatura")
def assinatura_atual(authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_autenticado(authorization)
    try:
        return resumo_publico(usuario.tenant_id)
    except (AssinaturaIndisponivel, HistoricoIndisponivel) as exc:
        raise HTTPException(status_code=503, detail="Não consegui consultar sua assinatura agora.") from exc


@app.post("/api/assinatura/checkout")
def assinatura_checkout(request: Request, authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_autenticado(authorization)
    try:
        return {"url": criar_checkout(usuario.tenant_id, usuario.email, _url_publica(request))}
    except Exception as exc:
        registrar("erro", "checkout_falhou", excecao=exc, usuario=usuario.id)
        raise HTTPException(status_code=503, detail="Não consegui abrir o pagamento agora. Tente de novo.") from exc


@app.post("/api/assinatura/portal")
def assinatura_portal(request: Request, authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_autenticado(authorization)
    try:
        return {"url": criar_portal(usuario.tenant_id, _url_publica(request))}
    except AssinaturaIndisponivel as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        registrar("erro", "portal_assinatura_falhou", excecao=exc, usuario=usuario.id)
        raise HTTPException(status_code=503, detail="Não consegui abrir o portal de assinatura agora.") from exc


@app.post("/api/stripe/webhook")
async def stripe_webhook(request: Request) -> dict:
    """Recebe os avisos do Stripe. Sem assinatura válida (STRIPE_WEBHOOK_SECRET)
    responde 400 e não altera nada."""
    if not os.environ.get("STRIPE_WEBHOOK_SECRET"):
        raise _indisponivel(RuntimeError("STRIPE_WEBHOOK_SECRET não configurada"))
    corpo = await request.body()
    try:
        tipo = processar_webhook(corpo, request.headers.get("stripe-signature"))
    except WebhookInvalido as exc:
        raise HTTPException(status_code=400, detail="Assinatura do webhook inválida.") from exc
    except Exception as exc:
        # 500 faz o Stripe reenviar o evento depois — melhor do que perder a
        # mudança de status de uma assinatura.
        registrar("erro", "webhook_stripe_falhou", excecao=exc)
        raise HTTPException(status_code=500, detail="Erro ao processar o evento.") from exc
    return {"recebido": tipo}


# ---------------------------------------------------------------------------
# Voz local (src/voz/): só com ALFRED_VOZ=1, quando o Alfred roda no próprio
# computador do usuário — o microfone e o alto-falante são os da máquina do
# servidor. Na nuvem estas rotas respondem "indisponível" e as bibliotecas de
# voz nunca são importadas.
# ---------------------------------------------------------------------------


def _voz_ligada() -> bool:
    return os.environ.get("ALFRED_VOZ") == "1"


def _exigir_voz_local(request: Request) -> None:
    """Só o próprio computador controla o microfone: pedido que passou por
    proxy (X-Forwarded-For) ou veio de outro endereço é recusado."""
    if not _voz_ligada():
        raise HTTPException(status_code=404)
    host = request.client.host if request.client else ""
    if host not in ("127.0.0.1", "::1", "localhost", "testclient") or request.headers.get("x-forwarded-for"):
        raise HTTPException(status_code=403, detail="A voz só pode ser controlada no próprio computador do Alfred.")


@app.get("/api/voz/config")
def voz_config(request: Request) -> dict:
    if not _voz_ligada():
        return {"disponivel": False}
    _exigir_voz_local(request)
    from voz import config as config_voz
    from voz.servico import obter_servico

    atual = config_voz.carregar()
    return {
        "disponivel": True,
        "entrada": atual.entrada,
        "resposta": atual.resposta,
        "voz": atual.voz,
        "vozes": list(config_voz.VOZES_PT_BR),
        "estado": obter_servico().estado,
    }


@app.put("/api/voz/config")
def voz_salvar_config(request: Request, corpo: dict = Body(...)) -> dict:
    _exigir_voz_local(request)
    from voz import config as config_voz
    from voz.servico import obter_servico

    novo = config_voz.atualizar(corpo if isinstance(corpo, dict) else {})
    obter_servico().aplicar_config()
    return {"disponivel": True, "entrada": novo.entrada, "resposta": novo.resposta, "voz": novo.voz}


@app.get("/api/voz/eventos")
async def voz_eventos(request: Request) -> StreamingResponse:
    """Server-Sent Events: estado da escuta, "Alfred" ouvido e o texto
    transcrito — a tela envia esse texto ao chat como se fosse digitado."""
    _exigir_voz_local(request)
    import asyncio
    import queue as fila_mod

    from voz.servico import obter_servico

    servico = obter_servico()
    fila = servico.assinar()

    async def gerar():
        try:
            while not await request.is_disconnected():
                try:
                    evento = await asyncio.to_thread(fila.get, True, 15)
                    yield f"data: {json.dumps(evento, ensure_ascii=False)}\n\n"
                except fila_mod.Empty:
                    yield ": ainda aqui\n\n"  # mantém a conexão aberta
        finally:
            servico.cancelar_assinatura(fila)

    return StreamingResponse(gerar(), media_type="text/event-stream", headers={"Cache-Control": "no-store"})


@app.post("/api/voz/falar")
def voz_falar(request: Request, corpo: dict = Body(...)) -> dict:
    _exigir_voz_local(request)
    from voz import config as config_voz
    from voz.servico import obter_servico

    texto = (corpo or {}).get("texto") if isinstance(corpo, dict) else None
    if not isinstance(texto, str) or not texto.strip():
        raise HTTPException(status_code=400, detail="'texto' é obrigatório.")
    if not config_voz.carregar().resposta:
        return {"falando": False, "motivo": "resposta por voz desligada"}
    return {"falando": obter_servico().falar(texto[:20000])}


@app.post("/api/voz/parar")
def voz_parar(request: Request) -> dict:
    _exigir_voz_local(request)
    from voz.servico import obter_servico

    obter_servico().parar_fala()
    return {"ok": True}


def _iniciar_voz() -> None:
    """Liga a escuta ao subir o servidor, se "entrada por voz" estiver salva
    como ligada. Em segundo plano: carregar os modelos leva alguns segundos e
    não pode atrasar a abertura do Alfred."""
    from voz.servico import obter_servico

    try:
        obter_servico().aplicar_config()
        obter_servico().preaquecer()
    except Exception as exc:  # noqa: BLE001 — voz com problema nunca impede o Alfred de abrir
        registrar("erro", "voz_inicio_falhou", excecao=exc)


if _voz_ligada():
    import threading

    threading.Thread(target=_iniciar_voz, name="alfred-voz-inicio", daemon=True).start()


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


def _indisponivel(exc: Exception) -> HTTPException:
    """501 com mensagem para o cliente; o motivo técnico (qual variável falta)
    vai só para o registro do servidor."""
    registrar("aviso", "recurso_indisponivel", excecao=exc)
    return HTTPException(
        status_code=501,
        detail="Este recurso ainda não está disponível nesta instalação do Alfred. Fale com o suporte.",
    )


def _usuario_autenticado(authorization: str | None) -> Usuario:
    """Dono da requisição (ver src/auth.py). 401 sem sessão válida, 503 se o
    serviço de login não responder — nunca deixa passar sem usuário."""
    try:
        return obter_usuario(authorization)
    except NaoAutenticado as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except AuthIndisponivel as exc:
        registrar("erro", "login_indisponivel", excecao=exc)
        raise HTTPException(
            status_code=503, detail="O serviço de login está fora do ar. Tente de novo em instantes."
        ) from exc


_MENSAGENS_PAYWALL = {
    "sem_assinatura": (
        "Sua conta está pronta. Para analisar as planilhas da sua empresa, ative a assinatura — "
        "o pagamento é feito com segurança pelo Stripe."
    ),
    "pagamento_pendente": "O último pagamento não foi aprovado. Atualize o cartão para continuar usando o Alfred.",
    "cancelada": "Sua assinatura foi encerrada. Assine de novo para voltar a usar o Alfred.",
}


def _usuario_assinante(authorization: str | None) -> Usuario:
    """Usuário logado E com assinatura ativa (ou em teste grátis). 402 com o
    motivo e o caminho para resolver quando não tem — nunca libera por
    padrão se não conseguir confirmar o pagamento (503)."""
    usuario = _usuario_autenticado(authorization)
    try:
        liberado, motivo = acesso_liberado(usuario.tenant_id)
    except (AssinaturaIndisponivel, HistoricoIndisponivel) as exc:
        registrar("erro", "assinatura_indisponivel", excecao=exc, usuario=usuario.id)
        raise HTTPException(
            status_code=503, detail="Não consegui confirmar sua assinatura agora. Tente de novo."
        ) from exc
    except Exception as exc:
        registrar("erro", "assinatura_erro_inesperado", excecao=exc, usuario=usuario.id)
        raise HTTPException(
            status_code=503, detail="Não consegui confirmar sua assinatura agora. Tente de novo."
        ) from exc
    if not liberado:
        raise HTTPException(status_code=402, detail={"codigo": motivo, "mensagem": _MENSAGENS_PAYWALL[motivo]})
    return usuario


def _url_publica(request: Request) -> str:
    """Endereço público do app para os links de volta do Stripe."""
    configurada = os.environ.get("ALFRED_URL_PUBLICA")
    if configurada:
        return configurada.rstrip("/")
    return str(request.base_url).rstrip("/")


def _validar_uploads(arquivos: list[UploadFile]) -> None:
    if len(arquivos) > MAX_ARQUIVOS:
        raise HTTPException(status_code=400, detail=f"Envie no máximo {MAX_ARQUIVOS} arquivos.")
    for arquivo in arquivos:
        nome = (arquivo.filename or "").lower()
        if not nome.endswith(EXTENSOES_ACEITAS):
            raise HTTPException(
                status_code=400,
                detail=f"Arquivo '{arquivo.filename}' não é um formato aceito ({', '.join(EXTENSOES_ACEITAS)}).",
            )


def _classificar_arquivos(conteudos: dict[str, bytes]) -> dict[str, tuple[str, bytes]]:
    """Identifica qual arquivo é qual planilha. Primeiro tenta pelo nome
    (rápido e sem ambiguidade); para o que sobrar sem nome reconhecido, tenta
    de novo olhando as colunas de dentro do arquivo (ver
    ingest.identificar_planilha_por_conteudo) — assim um arquivo baixado com
    qualquer nome (ex. "Planilha1.xlsx") ainda é aceito, desde que as
    colunas batam com uma das 3 planilhas esperadas. Guarda o nome original
    (não só os bytes) porque a extensão dele decide, mais adiante, se é lido
    como .csv ou Excel (ver ingest._ler_planilha)."""
    mapeado: dict[str, tuple[str, bytes]] = {}
    sem_nome_reconhecido: dict[str, bytes] = {}
    for nome, dados in conteudos.items():
        if "venda" in nome:
            mapeado["vendas"] = (nome, dados)
        elif "estoque" in nome:
            mapeado["estoque"] = (nome, dados)
        elif "fornecedor" in nome:
            mapeado["fornecedores"] = (nome, dados)
        else:
            sem_nome_reconhecido[nome] = dados

    for nome, dados in sem_nome_reconhecido.items():
        if mapeado.keys() >= {"vendas", "estoque", "fornecedores"}:
            break
        categoria = identificar_planilha_por_conteudo(nome, dados)
        if categoria and categoria not in mapeado:
            mapeado[categoria] = (nome, dados)

    return mapeado


def _buffer_com_nome(nome_e_dados: tuple[str, bytes]) -> io.BytesIO:
    nome, dados = nome_e_dados
    buffer = io.BytesIO(dados)
    buffer.name = nome  # ingest._ler_planilha decide csv/Excel por esta extensão
    return buffer


def _parse_json_seguro(texto: str, padrao):
    try:
        return json.loads(texto) if texto else padrao
    except (json.JSONDecodeError, TypeError):
        return padrao


@app.post("/api/chat")
async def chat(
    message: str = Form(""),
    files: list[UploadFile] = File(default=[]),
    history: str = Form("[]"),
    analysis_context: str = Form("null"),
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    # Orçamento de tempo do pedido (item 15): conta desde a chegada, inclui
    # ler as planilhas e calcular; a IA só recebe o que sobra, com margem de
    # 3 s para montar e devolver a resposta antes do maxDuration da Vercel.
    prazo_ia = time.monotonic() + ORCAMENTO_SEGUNDOS_PEDIDO - 3
    usuario = _usuario_assinante(authorization)

    historico = _parse_json_seguro(history, [])
    contexto_anterior = _parse_json_seguro(analysis_context, None)
    modo = "anthropic" if os.environ.get("ANTHROPIC_API_KEY") else "mock"

    arquivos_validos = [f for f in files if f is not None and f.filename]
    payload: dict | None = contexto_anterior
    arquivos_novos = False
    avisos_ingestao: list[str] = []

    if arquivos_validos:
        _validar_uploads(arquivos_validos)

        conteudos: dict[str, bytes] = {}
        for arquivo in arquivos_validos:
            dados = await arquivo.read()
            nome = arquivo.filename.lower()
            if nome.endswith(".zip"):
                if len(dados) > MAX_BYTES_ZIP:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Arquivo '{arquivo.filename}' excede o limite de "
                        f"{MAX_BYTES_ZIP // (1024 * 1024)}MB para .zip.",
                    )
                try:
                    conteudos.update(extrair_arquivos_zip(dados, MAX_BYTES_POR_ARQUIVO))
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
                    raise HTTPException(
                        status_code=400,
                        detail=f"Arquivo '{arquivo.filename}' excede o limite de "
                        f"{MAX_BYTES_POR_ARQUIVO // (1024 * 1024)}MB.",
                    )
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
            dados_carregados = carregar_dados(
                _buffer_com_nome(mapeado["vendas"]),
                _buffer_com_nome(mapeado["estoque"]),
                _buffer_com_nome(mapeado["fornecedores"]),
            )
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

    uso_ia: dict = {}
    try:
        reply, documentos, periodo_solicitado, payload = gerar_resposta_chat(
            message, payload, arquivos_novos, historico, uso=uso_ia, prazo=prazo_ia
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
            pedidos_historico = buscar_historico_completo(usuario.tenant_id)
            if pedidos_historico.empty:
                reply += (
                    "\n\n_Ainda não há histórico de pedidos salvo — envie as planilhas pelo "
                    "chat ao menos uma vez para começar a acumular dados de períodos "
                    "anteriores._"
                )
            else:
                referencia = pd.Timestamp.now().normalize()
                resultado_periodo = consultar_periodo(pedidos_historico, periodo_solicitado, referencia)
                reply += "\n\n" + construir_resposta_historico(resultado_periodo)
        except HistoricoIndisponivel:
            reply += (
                "\n\n_Consulta ao histórico por período ainda não está configurada neste "
                "ambiente (requer SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY)._"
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

    return JSONResponse(
        {
            "reply": reply,
            "documents": [{"name": nome, "content": conteudo} for nome, conteudo in documentos.items()],
            "analysis_context": payload,
            "modo": modo,
            "uso_ia": uso_ia or None,
        }
    )


@app.post("/api/backtest")
async def backtest(
    files: list[UploadFile] = File(default=[]),
    janela_dias: int = Form(90),
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    """Roda o backtest (src/backtest.py) sobre as 3 planilhas enviadas:
    estima em R$ quanto o Alfred teria evitado em ruptura e em capital
    parado em excesso nos últimos `janela_dias` dias. `vendas.csv` precisa
    cobrir pelo menos essa janela para a simulação ter dado suficiente —
    quanto mais histórico, melhor a estimativa.

    Sempre devolve as premissas da estimativa junto do número (ver
    backtest.PREMISSAS_BACKTEST) — nunca um R$ sem o contexto de como foi
    calculado.
    """
    _usuario = _usuario_assinante(authorization)

    arquivos_validos = [f for f in files if f is not None and f.filename]
    if not arquivos_validos:
        raise HTTPException(status_code=400, detail="Envie vendas.csv, estoque.csv e fornecedores.csv.")
    _validar_uploads(arquivos_validos)

    conteudos: dict[str, bytes] = {}
    for arquivo in arquivos_validos:
        dados = await arquivo.read()
        nome = arquivo.filename.lower()
        if nome.endswith(".zip"):
            if len(dados) > MAX_BYTES_ZIP:
                raise HTTPException(
                    status_code=400,
                    detail=f"Arquivo '{arquivo.filename}' excede o limite de "
                    f"{MAX_BYTES_ZIP // (1024 * 1024)}MB para .zip.",
                )
            try:
                conteudos.update(extrair_arquivos_zip(dados, MAX_BYTES_POR_ARQUIVO))
            except SchemaError as exc:
                return JSONResponse(
                    {"erro": f"Não consegui ler o arquivo '{arquivo.filename}': {exc}"}, status_code=400
                )
        else:
            if len(dados) > MAX_BYTES_POR_ARQUIVO:
                raise HTTPException(
                    status_code=400,
                    detail=f"Arquivo '{arquivo.filename}' excede o limite de "
                    f"{MAX_BYTES_POR_ARQUIVO // (1024 * 1024)}MB.",
                )
            conteudos[nome] = dados

    mapeado = _classificar_arquivos(conteudos)
    faltando = {"vendas", "estoque", "fornecedores"} - mapeado.keys()
    if faltando:
        return JSONResponse(
            {"erro": f"Não consegui identificar {', '.join(sorted(faltando))} entre os arquivos enviados."},
            status_code=400,
        )

    try:
        dados_carregados = carregar_dados(
            _buffer_com_nome(mapeado["vendas"]),
            _buffer_com_nome(mapeado["estoque"]),
            _buffer_com_nome(mapeado["fornecedores"]),
        )
    except SchemaError as exc:
        return JSONResponse({"erro": f"As planilhas enviadas têm um problema de formato: {exc}"}, status_code=400)

    hoje = dados_carregados.vendas["data"].max() + pd.Timedelta(days=1)
    resultado = executar_backtest(
        dados_carregados.vendas,
        dados_carregados.estoque,
        dados_carregados.fornecedores,
        hoje=hoje,
        janela_dias=janela_dias,
    )
    payload_backtest = montar_payload_backtest(resultado, hoje)
    documento = _construir_doc_backtest(payload_backtest)

    return JSONResponse(
        {
            "backtest": payload_backtest,
            "documents": [{"name": "backtest.md", "content": documento}],
        }
    )


@app.post("/api/backtest-comparativo")
async def backtest_comparativo(
    files: list[UploadFile] = File(default=[]),
    janela_dias: int = Form(180),
    passo_dias: int = Form(7),
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    """Roda o backtest comparativo em janela deslizante (Parte 2 da Fase 2,
    `backtest.executar_backtest_comparativo`) sobre as 3 planilhas
    enviadas: compara a média móvel atual (baseline) com a nova previsão
    de demanda (sazonalidade/tendência/calendário), checkpoint a
    checkpoint, sem usar dado futuro em nenhum deles.

    Sempre devolve as premissas junto do número (ver
    `backtest.PREMISSAS_BACKTEST_COMPARATIVO`) e os casos em que o método
    novo perdeu — nunca escondidos (critério de aprovação 2.6 do plano da
    Fase 2)."""
    _usuario = _usuario_assinante(authorization)

    arquivos_validos = [f for f in files if f is not None and f.filename]
    if not arquivos_validos:
        raise HTTPException(status_code=400, detail="Envie vendas.csv, estoque.csv e fornecedores.csv.")
    _validar_uploads(arquivos_validos)

    conteudos: dict[str, bytes] = {}
    for arquivo in arquivos_validos:
        dados = await arquivo.read()
        nome = arquivo.filename.lower()
        if nome.endswith(".zip"):
            if len(dados) > MAX_BYTES_ZIP:
                raise HTTPException(
                    status_code=400,
                    detail=f"Arquivo '{arquivo.filename}' excede o limite de "
                    f"{MAX_BYTES_ZIP // (1024 * 1024)}MB para .zip.",
                )
            try:
                conteudos.update(extrair_arquivos_zip(dados, MAX_BYTES_POR_ARQUIVO))
            except SchemaError as exc:
                return JSONResponse(
                    {"erro": f"Não consegui ler o arquivo '{arquivo.filename}': {exc}"}, status_code=400
                )
        else:
            if len(dados) > MAX_BYTES_POR_ARQUIVO:
                raise HTTPException(
                    status_code=400,
                    detail=f"Arquivo '{arquivo.filename}' excede o limite de "
                    f"{MAX_BYTES_POR_ARQUIVO // (1024 * 1024)}MB.",
                )
            conteudos[nome] = dados

    mapeado = _classificar_arquivos(conteudos)
    faltando = {"vendas", "estoque", "fornecedores"} - mapeado.keys()
    if faltando:
        return JSONResponse(
            {"erro": f"Não consegui identificar {', '.join(sorted(faltando))} entre os arquivos enviados."},
            status_code=400,
        )

    try:
        dados_carregados = carregar_dados(
            _buffer_com_nome(mapeado["vendas"]),
            _buffer_com_nome(mapeado["estoque"]),
            _buffer_com_nome(mapeado["fornecedores"]),
        )
    except SchemaError as exc:
        return JSONResponse({"erro": f"As planilhas enviadas têm um problema de formato: {exc}"}, status_code=400)

    hoje = dados_carregados.vendas["data"].max() + pd.Timedelta(days=1)
    resultado = executar_backtest_comparativo(
        dados_carregados.vendas,
        dados_carregados.estoque,
        dados_carregados.fornecedores,
        hoje=hoje,
        janela_dias=janela_dias,
        passo_dias=passo_dias,
        eventos_comerciais=EVENTOS_COMERCIAIS,
    )
    payload_comparativo = montar_payload_backtest_comparativo(resultado, hoje)
    documento = _construir_doc_backtest_comparativo(payload_comparativo)

    return JSONResponse(
        {
            "backtest_comparativo": payload_comparativo,
            "documents": [{"name": "backtest_comparativo.md", "content": documento}],
        }
    )


_MEDIA_TYPE_POR_FORMATO = {
    "pdf": "application/pdf",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "csv": "text/csv",
}


@app.post("/api/exportar")
async def exportar(
    corpo: dict = Body(...),
    authorization: str | None = Header(default=None),
) -> Response:
    """Exporta em PDF, XLSX ou CSV (ver src/exportacao.py) um documento ou
    plano de compras que o chat já gerou — reaproveita o `payload`/
    `documentos` que o frontend já tem em memória (resposta de /api/chat,
    /api/backtest ou /api/backtest-comparativo), sem refazer nenhum
    cálculo.

    Corpo esperado: {"formato": "pdf"|"xlsx"|"csv",
    "documento": {"name":..., "content":...}  (obrigatório só para "pdf"),
    "analysis_context": <payload>              (obrigatório só para "xlsx"/"csv"),
    "tipo": "plano_de_compras"|"backtest_comparativo" (opcional, default
    "plano_de_compras" — só importa para "xlsx"/"csv": decide qual
    payload/planilha `analysis_context` representa)}.
    """
    usuario = _usuario_assinante(authorization)

    formato = corpo.get("formato")
    if formato not in _MEDIA_TYPE_POR_FORMATO:
        raise HTTPException(status_code=400, detail="'formato' deve ser 'pdf', 'xlsx' ou 'csv'.")

    if formato == "pdf":
        documento = corpo.get("documento") or {}
        if not isinstance(documento, dict):
            raise HTTPException(status_code=400, detail="'documento' deve ser um objeto com 'name' e 'content'.")
        conteudo_markdown = documento.get("content")
        if not conteudo_markdown or not isinstance(conteudo_markdown, str):
            raise HTTPException(status_code=400, detail="'documento.content' é obrigatório para exportar em PDF.")
        # Só o nome-base, sem caracteres que quebrem o cabeçalho Content-Disposition.
        nome_base = re.sub(r"[^\w.-]", "_", Path(str(documento.get("name") or "relatorio")).stem) or "relatorio"
        try:
            conteudo = gerar_pdf_documento(nome_base, conteudo_markdown)
        except Exception as exc:
            registrar("aviso", "exportar_pdf_falhou", excecao=exc, usuario=usuario.id)
            raise HTTPException(status_code=400, detail="Não consegui montar o PDF a partir deste documento.") from exc
        nome_arquivo = f"{nome_base}.pdf"
    else:
        payload = corpo.get("analysis_context")
        if not payload:
            raise HTTPException(status_code=400, detail="'analysis_context' é obrigatório para exportar em XLSX/CSV.")
        if not isinstance(payload, dict):
            raise HTTPException(status_code=400, detail="'analysis_context' deve ser um objeto.")
        tipo = corpo.get("tipo") or "plano_de_compras"
        chave_linhas = "skus" if tipo != "backtest_comparativo" else None
        if chave_linhas and not isinstance(payload.get(chave_linhas) or [], list):
            raise HTTPException(status_code=400, detail="'analysis_context.skus' deve ser uma lista de SKUs.")
        try:
            if tipo == "backtest_comparativo":
                if formato == "xlsx":
                    conteudo = gerar_xlsx_backtest_comparativo(payload)
                    nome_arquivo = "backtest_comparativo.xlsx"
                else:
                    conteudo = gerar_csv_backtest_comparativo(payload)
                    nome_arquivo = "backtest_comparativo.csv"
            elif formato == "xlsx":
                conteudo = gerar_xlsx_plano_compras(payload)
                nome_arquivo = "plano_de_compras.xlsx"
            else:
                conteudo = gerar_csv_plano_compras(payload)
                nome_arquivo = "plano_de_compras.csv"
        except Exception as exc:
            # O payload vem do navegador: um analysis_context adulterado ou de
            # uma versão antiga do app nunca deve virar um 500.
            registrar("aviso", "exportar_planilha_falhou", excecao=exc, formato=formato, usuario=usuario.id)
            raise HTTPException(
                status_code=400,
                detail="Não consegui montar a planilha a partir destes dados — "
                "gere a análise de novo e tente outra vez.",
            ) from exc

    return Response(
        content=conteudo,
        media_type=_MEDIA_TYPE_POR_FORMATO[formato],
        headers={"Content-Disposition": f'attachment; filename="{nome_arquivo}"'},
    )


@app.get("/api/report")
def report(authorization: str | None = Header(default=None)) -> JSONResponse:
    """Endpoint legado: gera o relatório único (mesmo formato da CLI)."""
    usuario = _usuario_assinante(authorization)

    try:
        dados = carregar_dados(
            ROOT_DIR / "data" / "vendas.csv",
            ROOT_DIR / "data" / "estoque.csv",
            ROOT_DIR / "data" / "fornecedores.csv",
        )
    except SchemaError as exc:
        return JSONResponse({"erro": str(exc)}, status_code=400)

    hoje = dados.vendas["data"].max() + pd.Timedelta(days=1)
    resultado = analisar_skus(
        dados.vendas, dados.estoque, dados.fornecedores, hoje=hoje, eventos_comerciais=EVENTOS_COMERCIAIS
    )

    try:
        markdown = gerar_relatorio_markdown(resultado, hoje)
    except Exception as exc:  # noqa: BLE001 — falha aqui é registrada e nunca derruba o fluxo principal
        registrar("erro", "relatorio_ia_falhou", excecao=exc, usuario=usuario.id)
        return JSONResponse(
            {"erro": "A inteligência artificial não respondeu agora. Tente de novo em instantes."}, status_code=502
        )

    return JSONResponse(
        {
            "markdown": markdown,
            "data_referencia": hoje.date().isoformat(),
            "modo": "anthropic" if os.environ.get("ANTHROPIC_API_KEY") else "mock",
        }
    )


@app.get("/api/historico/{nome_periodo}")
def historico_periodo(nome_periodo: str, authorization: str | None = Header(default=None)) -> JSONResponse:
    """Consulta o histórico persistente de pedidos por período nomeado (ex.:
    mes_atual, trimestre_anterior, ultimos_90_dias — ver /api/historico para a
    lista completa). Requer SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY
    configuradas; sem isso, retorna 501 explicando o que falta, nunca um erro
    genérico."""
    usuario = _usuario_assinante(authorization)

    if nome_periodo not in listar_periodos_disponiveis():
        raise HTTPException(
            status_code=404,
            detail=f"Período desconhecido: '{nome_periodo}'. Opções: {listar_periodos_disponiveis()}",
        )

    try:
        pedidos = buscar_historico_completo(usuario.tenant_id)
    except HistoricoIndisponivel as exc:
        raise _indisponivel(exc) from exc

    if pedidos.empty:
        return JSONResponse(
            {"erro": "Nenhum pedido no histórico ainda — envie as planilhas pelo menos uma vez pelo chat."},
            status_code=404,
        )

    referencia = pd.Timestamp.now().normalize()
    resultado = consultar_periodo(pedidos, nome_periodo, referencia)
    return JSONResponse(resultado)


@app.get("/api/historico")
def historico_periodos_disponiveis(authorization: str | None = Header(default=None)) -> JSONResponse:
    _usuario = _usuario_assinante(authorization)
    return JSONResponse({"periodos_disponiveis": listar_periodos_disponiveis()})


@app.get("/api/dashboard")
def dashboard_dados(
    desde: str | None = None,
    ate: str | None = None,
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    """Métricas agregadas para o dashboard do banco de dados: visão geral do
    histórico de pedidos, série mensal (para o gráfico de tendência) e
    estatísticas de uso do chat. Requer SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY
    configuradas — sem isso, 501 explicando o que falta, igual aos outros
    endpoints de histórico. Sem nenhum pedido salvo ainda,
    `resumo_geral`/`serie_mensal` voltam vazios em vez de erro — a página
    trata isso como "sem dados ainda", não como falha.

    `desde`/`ate` (query params, "AAAA-MM-DD", opcionais) restringem tudo a
    um período — sem eles, soma o histórico inteiro (comportamento anterior,
    preservado). `intervalo_disponivel` devolve a menor/maior data que
    existe no histórico, para a página desenhar os seletores de data já com
    limites corretos.
    """
    usuario = _usuario_assinante(authorization)

    try:
        pedidos = buscar_historico_completo(usuario.tenant_id)
    except HistoricoIndisponivel as exc:
        raise _indisponivel(exc) from exc

    referencia = pd.Timestamp.now().normalize()

    intervalo_disponivel = None
    if not pedidos.empty:
        intervalo_disponivel = {
            "min": pedidos["data"].min().date().isoformat(),
            "max": pedidos["data"].max().date().isoformat(),
        }

    desde_ts = pd.Timestamp(desde) if desde else None
    ate_ts = pd.Timestamp(ate) if ate else None
    pedidos_periodo = filtrar_por_data(pedidos, desde_ts, ate_ts) if not pedidos.empty else pedidos

    if pedidos_periodo.empty:
        resumo_geral = None
        serie = []
    else:
        resumo_geral = calcular_metricas_periodo(pedidos_periodo)
        if desde_ts is not None or ate_ts is not None:
            referencia_serie = ate_ts if ate_ts is not None else pedidos_periodo["data"].max()
            inicio_serie = desde_ts if desde_ts is not None else pedidos_periodo["data"].min()
            meses_no_intervalo = max(
                1,
                (referencia_serie.year - inicio_serie.year) * 12 + (referencia_serie.month - inicio_serie.month) + 1,
            )
            serie = serie_mensal(pedidos_periodo, meses=meses_no_intervalo, referencia=referencia_serie)
        else:
            serie = serie_mensal(pedidos_periodo, meses=12, referencia=referencia)

    try:
        estatisticas_chat = obter_estatisticas(desde=desde, ate=ate, tenant_id=usuario.tenant_id)
    except HistoricoIndisponivel:
        estatisticas_chat = None

    return JSONResponse(
        {
            "atualizado_em": referencia.date().isoformat(),
            "periodo_filtrado": {"desde": desde, "ate": ate} if (desde or ate) else None,
            "intervalo_disponivel": intervalo_disponivel,
            "resumo_geral": resumo_geral,
            "serie_mensal": serie,
            "chat": estatisticas_chat,
        }
    )


@app.post("/api/decisoes")
async def registrar_decisoes_endpoint(
    corpo: dict = Body(...),
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    """Registra a decisão do comprador sobre uma ou mais sugestões do
    Alfred (Parte 3 da Fase 2, ver src/decisoes.py): cada item de
    `decisoes` é o snapshot da sugestão (sku, previsão, cobertura,
    fornecedor sugerido etc. — o mesmo payload de /api/chat ou
    /api/backtest) mais a decisão em si (aceitou/ajustou/recusou/adiou).

    Corpo esperado: {"decisoes": [{"analise_id":..., "sku":...,
    "decisao":..., ...}, ...]}.

    DIFERENTE do logging best-effort de uso do chat: se o Supabase não
    estiver configurado/disponível, ou algum item do lote for inválido,
    esta rota devolve erro explícito (501/400) em vez de fingir sucesso —
    o frontend deve guardar a decisão em localStorage e tentar reenviar
    depois (nunca perder a sugestão silenciosamente)."""
    usuario = _usuario_assinante(authorization)

    decisoes_recebidas = corpo.get("decisoes")
    if not isinstance(decisoes_recebidas, list) or not decisoes_recebidas:
        raise HTTPException(status_code=400, detail="'decisoes' deve ser uma lista não vazia.")

    try:
        resultado = registrar_decisoes(decisoes_recebidas, tenant_id=usuario.tenant_id)
    except DecisaoInvalida as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except HistoricoIndisponivel as exc:
        raise _indisponivel(exc) from exc

    return JSONResponse({"linhas_recebidas": resultado.linhas_recebidas, "linhas_gravadas": resultado.linhas_gravadas})


@app.post("/api/decisoes/resultado")
async def fechar_resultado_decisoes_endpoint(
    files: list[UploadFile] = File(default=[]),
    periodo_minimo_dias: int = Form(1),
    authorization: str | None = Header(default=None),
) -> JSONResponse:
    """Fecha o ciclo das decisões já registradas (Parte 3 da Fase 2, item
    3.4): a partir das 3 planilhas enviadas AGORA (a venda já registrada e
    o estoque atual), calcula quanto vendeu, se rompeu e quanto sobrou
    para cada decisão aberta (`resultado_calculado_em` nulo) com pelo
    menos `periodo_minimo_dias` desde que foi registrada — ver
    `decisoes.calcular_resultados_decisoes` para a conta e suas
    limitações (mesma reconstrução retroativa do backtest, sem snapshot
    diário de estoque)."""
    usuario = _usuario_assinante(authorization)

    arquivos_validos = [f for f in files if f is not None and f.filename]
    if not arquivos_validos:
        raise HTTPException(status_code=400, detail="Envie vendas.csv, estoque.csv e fornecedores.csv.")
    _validar_uploads(arquivos_validos)

    conteudos: dict[str, bytes] = {}
    for arquivo in arquivos_validos:
        dados = await arquivo.read()
        nome = arquivo.filename.lower()
        if nome.endswith(".zip"):
            if len(dados) > MAX_BYTES_ZIP:
                raise HTTPException(
                    status_code=400,
                    detail=f"Arquivo '{arquivo.filename}' excede o limite de "
                    f"{MAX_BYTES_ZIP // (1024 * 1024)}MB para .zip.",
                )
            try:
                conteudos.update(extrair_arquivos_zip(dados, MAX_BYTES_POR_ARQUIVO))
            except SchemaError as exc:
                return JSONResponse(
                    {"erro": f"Não consegui ler o arquivo '{arquivo.filename}': {exc}"}, status_code=400
                )
        else:
            if len(dados) > MAX_BYTES_POR_ARQUIVO:
                raise HTTPException(
                    status_code=400,
                    detail=f"Arquivo '{arquivo.filename}' excede o limite de "
                    f"{MAX_BYTES_POR_ARQUIVO // (1024 * 1024)}MB.",
                )
            conteudos[nome] = dados

    mapeado = _classificar_arquivos(conteudos)
    faltando = {"vendas", "estoque", "fornecedores"} - mapeado.keys()
    if faltando:
        return JSONResponse(
            {"erro": f"Não consegui identificar {', '.join(sorted(faltando))} entre os arquivos enviados."},
            status_code=400,
        )

    try:
        dados_carregados = carregar_dados(
            _buffer_com_nome(mapeado["vendas"]),
            _buffer_com_nome(mapeado["estoque"]),
            _buffer_com_nome(mapeado["fornecedores"]),
        )
    except SchemaError as exc:
        return JSONResponse({"erro": f"As planilhas enviadas têm um problema de formato: {exc}"}, status_code=400)

    hoje = dados_carregados.vendas["data"].max() + pd.Timedelta(days=1)
    estoque_atual_por_sku = dict(
        zip(dados_carregados.estoque["sku"], dados_carregados.estoque["estoque_atual"], strict=False)
    )

    try:
        resultado = fechar_resultado_decisoes(
            dados_carregados.vendas,
            estoque_atual_por_sku,
            hoje,
            periodo_minimo_dias=periodo_minimo_dias,
            tenant_id=usuario.tenant_id,
        )
    except HistoricoIndisponivel as exc:
        raise _indisponivel(exc) from exc

    return JSONResponse(
        {"decisoes_avaliadas": resultado.decisoes_avaliadas, "decisoes_atualizadas": resultado.decisoes_atualizadas}
    )


@app.get("/api/decisoes/painel")
def painel_decisoes(authorization: str | None = Header(default=None)) -> JSONResponse:
    """Painel simples de aprendizado (Parte 3 da Fase 2, item 3.5): taxa de
    aceitação por categoria e por motivo, e o erro de previsão realizado
    nas decisões já fechadas (ver /api/decisoes/resultado), separado entre
    quem aceitou e quem corrigiu o Alfred — sinaliza onde o modelo mais
    erra segundo o comprador. Requer SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY
    configuradas; sem isso, 501, mesmo padrão dos outros endpoints de
    histórico."""
    usuario = _usuario_assinante(authorization)

    try:
        painel = obter_painel_aprendizado(tenant_id=usuario.tenant_id)
    except HistoricoIndisponivel as exc:
        raise _indisponivel(exc) from exc

    return JSONResponse(painel)
