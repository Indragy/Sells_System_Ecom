"""CLI. `versao`/`saude` são plumbing da Fase 0; `calculadora` é a
primeira ferramenta de negócio de verdade — lê um JSON de entrada e
mostra o resultado da calculadora "e se?" (ver `alfred.engine.calculadora`).
Comandos maiores (`alfred plano`, `alfred metrics baseline`, gestão de
tenants) ainda chegam nas próximas fases.
"""

from __future__ import annotations

import json
from pathlib import Path

import typer

from alfred.engine.calculadora import CalculadoraEntrada, calcular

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


@app.command()
def calculadora(
    entrada_json: Path = typer.Argument(  # noqa: B008
        ..., help="Caminho de um arquivo JSON com os campos de CalculadoraEntrada."
    ),
) -> None:
    """Calcula estoque de segurança, ponto de pedido, quantidade
    sugerida e (opcional) taxa de canal e saldo financeiro real, a
    partir de um JSON de entrada — mesma lógica usada pela API e,
    depois, pela IA. Exemplo de entrada mínima:

    {"demanda_diaria_planejada": 5, "dias_de_historico_de_venda": 120,
     "lead_time_dias": 10, "lead_time_maximo_dias": 15,
     "ciclo_revisao_dias": 30, "estoque_disponivel": 0,
     "custo_unitario_reais": 20}
    """
    dados = json.loads(entrada_json.read_text(encoding="utf-8"))
    resultado = calcular(CalculadoraEntrada(**dados))
    typer.echo(resultado.model_dump_json(indent=2))


if __name__ == "__main__":
    app()
