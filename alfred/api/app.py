"""Aplicação FastAPI do Alfred. Autenticação por tenant e endpoints entram na Fase 6."""

from __future__ import annotations

from fastapi import FastAPI

from alfred import __version__
from alfred.config import get_settings
from alfred.log import configure_logging

configure_logging(get_settings().log_level)

app = FastAPI(
    title="Alfred API",
    version=__version__,
    description="Copiloto de compras para sellers multicanal. Sugere; nunca compra sozinho.",
)


@app.get("/health", tags=["infra"])
def health() -> dict[str, str]:
    """Verificação de vida usada pelo Docker Compose e pelo deploy."""
    return {"status": "ok", "version": __version__}
