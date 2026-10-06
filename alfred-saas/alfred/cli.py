"""Esqueleto da CLI — só `alfred versao` nesta fase.

Comandos de negócio (`alfred plano`, `alfred metrics baseline`, gestão de
tenants etc.) chegam nas Fases 2+. Por ora, isso só existe para provar que
o entry point `alfred` instala e roda desde a Fase 0.
"""
from __future__ import annotations

import typer

app = typer.Typer(
    add_completion=False,
    help="Alfred — copiloto de compras para sellers multicanal.",
)


@app.command()
def versao() -> None:
    """Mostra que a CLI está instalada e funcionando."""
    typer.echo("Alfred SaaS — Fase 0 (fundação).")


@app.command()
def saude() -> None:
    """Healthcheck local da CLI (equivalente ao /health da API)."""
    typer.echo("ok")


if __name__ == "__main__":
    app()
