"""
API serverless (Vercel) que expõe o mesmo pipeline de src/main.py via HTTP.

Endpoints:
  GET /api/health  -> healthcheck simples
  GET /api/report  -> roda ingest -> analysis -> ai_report e devolve o
                       markdown gerado (JSON com {markdown, data_referencia, modo}).

Nenhum cálculo numérico vive aqui: este arquivo só orquestra os mesmos
módulos de /src usados pela CLI. O sistema continua apenas recomendando
compras — nada aqui executa uma compra de verdade.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pandas as pd
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse

ROOT_DIR = Path(__file__).resolve().parent.parent
PUBLIC_DIR = ROOT_DIR / "public"
sys.path.insert(0, str(ROOT_DIR / "src"))

from ai_report import gerar_relatorio_markdown  # noqa: E402
from analysis import analisar_skus  # noqa: E402
from ingest import SchemaError, carregar_dados  # noqa: E402

app = FastAPI(title="Agente de Compras - API")


@app.get("/")
def home() -> FileResponse:
    # Toda requisição (página e API) passa por esta função no Vercel; a
    # própria FastAPI decide, pelo path, se serve a página ou os endpoints
    # abaixo. Isso evita misturar builds de função Python com build estático
    # no mesmo vercel.json (combinação não suportada pelo Vercel).
    return FileResponse(PUBLIC_DIR / "index.html")


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/report")
def report() -> JSONResponse:
    try:
        dados = carregar_dados(
            ROOT_DIR / "data" / "vendas.csv",
            ROOT_DIR / "data" / "estoque.csv",
            ROOT_DIR / "data" / "fornecedores.csv",
        )
    except SchemaError as exc:
        return JSONResponse({"erro": str(exc)}, status_code=400)

    hoje = dados.vendas["data"].max() + pd.Timedelta(days=1)
    resultado = analisar_skus(dados.vendas, dados.estoque, dados.fornecedores, hoje=hoje)

    try:
        markdown = gerar_relatorio_markdown(resultado, hoje)
    except Exception as exc:  # erro de API da Anthropic (chave inválida, rate limit, etc.)
        return JSONResponse({"erro": f"Falha ao gerar relatório via IA: {exc}"}, status_code=502)

    return JSONResponse(
        {
            "markdown": markdown,
            "data_referencia": hoje.date().isoformat(),
            "modo": "anthropic" if os.environ.get("ANTHROPIC_API_KEY") else "mock",
        }
    )
