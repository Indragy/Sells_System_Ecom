"""Backtest, comparativo de métodos, exportação (PDF/XLSX/CSV) e o relatório único de compatibilidade."""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
from fastapi import APIRouter, Body, File, Form, Header, HTTPException, UploadFile
from fastapi.responses import JSONResponse, Response

import cota_ia
from ai_report import (
    NOMES_DOCUMENTOS,
    _construir_doc_backtest,
    _construir_doc_backtest_comparativo,
    _construir_documentos,
    gerar_relatorio_markdown,
    montar_payload_backtest,
    montar_payload_backtest_comparativo,
)
from analysis import analisar_skus
from backtest import executar_backtest, executar_backtest_comparativo
from contexto_assinado import assinar, conferir
from exportacao import (
    gerar_csv_backtest_comparativo,
    gerar_csv_plano_compras,
    gerar_pdf_documento,
    gerar_xlsx_backtest_comparativo,
    gerar_xlsx_plano_compras,
)
from fontes import FontePlanilhas
from ingest import (
    SchemaError,
    extrair_arquivos_zip,
)
from registro import registrar
from rotas.comum import (
    EVENTOS_COMERCIAIS,
    MAX_BYTES_DESCOMPACTADO,
    MAX_BYTES_POR_ARQUIVO,
    MAX_BYTES_ZIP,
    ROOT_DIR,
    _buffer_com_nome,
    _classificar_arquivos,
    _usuario_assinante,
    _validar_uploads,
    arquivo_grande_demais,
)

router = APIRouter()


@router.post("/api/backtest")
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
                raise arquivo_grande_demais(arquivo.filename, MAX_BYTES_ZIP, zip_=True)
            try:
                conteudos.update(
                    extrair_arquivos_zip(dados, MAX_BYTES_DESCOMPACTADO, limite_bytes_total=MAX_BYTES_DESCOMPACTADO)
                )
            except SchemaError as exc:
                return JSONResponse(
                    {"erro": f"Não consegui ler o arquivo '{arquivo.filename}': {exc}"}, status_code=400
                )
        else:
            if len(dados) > MAX_BYTES_POR_ARQUIVO:
                raise arquivo_grande_demais(arquivo.filename, MAX_BYTES_POR_ARQUIVO)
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


@router.post("/api/backtest-comparativo")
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
                raise arquivo_grande_demais(arquivo.filename, MAX_BYTES_ZIP, zip_=True)
            try:
                conteudos.update(
                    extrair_arquivos_zip(dados, MAX_BYTES_DESCOMPACTADO, limite_bytes_total=MAX_BYTES_DESCOMPACTADO)
                )
            except SchemaError as exc:
                return JSONResponse(
                    {"erro": f"Não consegui ler o arquivo '{arquivo.filename}': {exc}"}, status_code=400
                )
        else:
            if len(dados) > MAX_BYTES_POR_ARQUIVO:
                raise arquivo_grande_demais(arquivo.filename, MAX_BYTES_POR_ARQUIVO)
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
            "backtest_comparativo": assinar(payload_comparativo, usuario.tenant_id),
            "documents": [{"name": "backtest_comparativo.md", "content": documento}],
        }
    )


_MEDIA_TYPE_POR_FORMATO = {
    "pdf": "application/pdf",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "csv": "text/csv",
}


@router.post("/api/exportar")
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

    # O que se exporta vem SEMPRE da análise assinada pelo servidor — nunca de
    # números ou texto montados no navegador (auditoria independente de
    # 10/11/2026: dava para gerar um "relatório Alfred" forjado).
    payload_recebido = corpo.get("analysis_context")
    if payload_recebido is not None and not isinstance(payload_recebido, dict):
        raise HTTPException(status_code=400, detail="'analysis_context' deve ser um objeto.")
    payload_conferido = conferir(payload_recebido, usuario.tenant_id) if payload_recebido else None
    if payload_recebido and payload_conferido is None:
        raise HTTPException(
            status_code=400,
            detail="Esta análise não pôde ser conferida pelo Alfred (alterada ou antiga) — gere a análise de novo.",
        )

    if formato == "pdf":
        documento = corpo.get("documento") or {}
        if not isinstance(documento, dict):
            raise HTTPException(status_code=400, detail="'documento' deve ser um objeto com 'name'.")
        nome_documento = Path(str(documento.get("name") or "")).name
        if payload_conferido is None or nome_documento not in NOMES_DOCUMENTOS:
            raise HTTPException(
                status_code=400,
                detail="Para o PDF, envie o nome de um dos documentos da análise e a análise ('analysis_context').",
            )
        try:
            conteudo_markdown = _construir_documentos(payload_conferido)[nome_documento]
        except Exception as exc:
            registrar("aviso", "exportar_pdf_falhou", excecao=exc, usuario=usuario.id)
            raise HTTPException(status_code=400, detail="Não consegui montar o PDF desta análise.") from exc
        nome_base = Path(nome_documento).stem
        conteudo = gerar_pdf_documento(nome_base, conteudo_markdown)
        nome_arquivo = f"{nome_base}.pdf"
    else:
        payload = payload_conferido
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


@router.get("/api/report")
def report(authorization: str | None = Header(default=None)) -> JSONResponse:
    """Endpoint legado: gera o relatório único (mesmo formato da CLI)."""
    usuario = _usuario_assinante(authorization)

    try:
        dados = FontePlanilhas(
            ROOT_DIR / "data" / "vendas.csv",
            ROOT_DIR / "data" / "estoque.csv",
            ROOT_DIR / "data" / "fornecedores.csv",
        ).carregar()
    except SchemaError as exc:
        return JSONResponse({"erro": str(exc)}, status_code=400)

    hoje = dados.vendas["data"].max() + pd.Timedelta(days=1)
    resultado = analisar_skus(
        dados.vendas, dados.estoque, dados.fornecedores, hoje=hoje, eventos_comerciais=EVENTOS_COMERCIAIS
    )

    # O relatório gasta até MAX_TOKENS_RESPOSTA de saída: reserva o dobro da
    # estimativa do chat e fica cobrado pelo pior caso (esta rota não mede o uso real).
    reserva_ia = 2 * cota_ia.estimativa_reserva_usd()
    if not cota_ia.reservar(usuario.tenant_id, reserva_ia):
        return JSONResponse(
            {"erro": "O limite diário de uso da inteligência artificial foi atingido. Tente de novo amanhã."},
            status_code=429,
        )
    try:
        markdown = gerar_relatorio_markdown(resultado, hoje)
    except Exception as exc:  # noqa: BLE001 — falha aqui é registrada e nunca derruba o fluxo principal
        cota_ia.ajustar(usuario.tenant_id, reserva_ia, 0)
        registrar("erro", "relatorio_ia_falhou", excecao=exc, usuario=usuario.id)
        return JSONResponse(
            {"erro": "A inteligência artificial não respondeu agora. Tente de novo em instantes."}, status_code=502
        )
    if not os.environ.get("ANTHROPIC_API_KEY"):
        cota_ia.ajustar(usuario.tenant_id, reserva_ia, 0)  # modo simulado: não gastou nada

    return JSONResponse(
        {
            "markdown": markdown,
            "data_referencia": hoje.date().isoformat(),
            "modo": "anthropic" if os.environ.get("ANTHROPIC_API_KEY") else "mock",
        }
    )
