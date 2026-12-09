"""Histórico de pedidos por período, dados do dashboard e registro/painel de decisões do comprador."""

from __future__ import annotations

import logging

import pandas as pd
from fastapi import APIRouter, Body, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import JSONResponse

from chat_logs import obter_estatisticas
from decisoes import (
    DecisaoInvalida,
    aprender_padroes,
    fechar_resultado_decisoes,
    obter_painel_aprendizado,
    registrar_decisoes,
)
from fontes import FontePlanilhas
from historico import (
    HistoricoIndisponivel,
    buscar_historico_completo,
    calcular_metricas_periodo,
    consultar_periodo,
    filtrar_por_data,
    listar_periodos_disponiveis,
    serie_mensal,
)
from ingest import (
    SchemaError,
    extrair_arquivos_zip,
)
from rotas.comum import (
    MAX_BYTES_POR_ARQUIVO,
    MAX_BYTES_ZIP,
    _buffer_com_nome,
    _classificar_arquivos,
    _indisponivel,
    _usuario_assinante,
    _validar_uploads,
)

logger = logging.getLogger("alfred.decisoes")
router = APIRouter()


@router.get("/api/historico/{nome_periodo}")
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


@router.get("/api/historico")
def historico_periodos_disponiveis(authorization: str | None = Header(default=None)) -> JSONResponse:
    _usuario = _usuario_assinante(authorization)
    return JSONResponse({"periodos_disponiveis": listar_periodos_disponiveis()})


@router.get("/api/dashboard")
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


@router.post("/api/decisoes")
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

    try:  # a decisão já está gravada; aprender é bônus e nunca derruba a resposta
        aprender_padroes(tenant_id=usuario.tenant_id)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Memória da loja não atualizada após decisões: %s", exc)
    return JSONResponse({"linhas_recebidas": resultado.linhas_recebidas, "linhas_gravadas": resultado.linhas_gravadas})


@router.post("/api/decisoes/resultado")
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
        dados_carregados = FontePlanilhas(
            _buffer_com_nome(mapeado["vendas"]),
            _buffer_com_nome(mapeado["estoque"]),
            _buffer_com_nome(mapeado["fornecedores"]),
        ).carregar()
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


@router.get("/api/decisoes/painel")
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
