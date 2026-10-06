"""CLI do Alfred (`alfred ...`).

Fase 0 traz só os comandos de diagnóstico. Importação, plano, relatório,
baseline, métricas e gestão de tenants entram nas fases seguintes.
"""

from __future__ import annotations

import typer

from alfred import __version__
from alfred.config import get_settings

app = typer.Typer(
    name="alfred",
    help="Alfred — copiloto de compras para sellers multicanal.",
    no_args_is_help=True,
)


@app.command()
def versao() -> None:
    """Mostra a versão instalada do Alfred."""
    typer.echo(f"Alfred {__version__}")


@app.command()
def diagnostico() -> None:
    """Mostra a configuração ativa, sem exibir segredos."""
    settings = get_settings()
    banco = settings.database_url.split("://", 1)[0]
    typer.echo(f"Ambiente:        {settings.alfred_env}")
    typer.echo(f"Banco:           {banco}")
    typer.echo(f"IA (Anthropic):  {'ativa' if settings.ai_enabled else 'desativada'}")
    typer.echo(f"Modelo:          {settings.anthropic_model or '(não definido)'}")
    typer.echo(f"Embeddings:      {settings.embedding_provider}")


if __name__ == "__main__":
    app()
