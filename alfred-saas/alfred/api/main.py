"""Esqueleto da API — só o healthcheck nesta fase.

Endpoints de negócio (planos, aprovação, chat "e se?", métricas) chegam na
Fase 6, com autenticação por tenant. Por ora, isso só existe para provar
que `uv run uvicorn alfred.api.main:app` funciona desde a Fase 0.
"""
from __future__ import annotations

from fastapi import FastAPI

app = FastAPI(title="Alfred API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
