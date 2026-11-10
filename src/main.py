"""
CLI do agente de compras: roda o pipeline completo.

    ingest.py -> analysis.py -> ai_report.py -> salva markdown em /output

O sistema NUNCA compra sozinho: o resultado é sempre um relatório com
sugestões para um humano decidir.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import typer

SRC_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SRC_DIR))

from ai_report import gerar_relatorio_markdown  # noqa: E402
from analysis import analisar_skus  # noqa: E402
from fontes import FontePlanilhas  # noqa: E402
from ingest import SchemaError  # noqa: E402

ROOT_DIR = SRC_DIR.parent

app = typer.Typer(add_completion=False, help="Alfred — agente de IA para o setor de compras do e-commerce.")


@app.command()
def rodar(
    vendas: Path = typer.Option(ROOT_DIR / "data" / "vendas.csv", help="Caminho do CSV de vendas."),
    estoque: Path = typer.Option(ROOT_DIR / "data" / "estoque.csv", help="Caminho do CSV de estoque."),
    fornecedores: Path = typer.Option(ROOT_DIR / "data" / "fornecedores.csv", help="Caminho do CSV de fornecedores."),
    saida_dir: Path = typer.Option(ROOT_DIR / "output", help="Diretório onde salvar o relatório."),
    modelo: str = typer.Option(None, help="Modelo da Anthropic a usar (padrão: ANTHROPIC_MODEL ou claude-sonnet-5)."),
) -> None:
    """Roda o pipeline completo e salva o relatório em
    /output/relatorio_compras_<data>.md
    """
    typer.echo("1/4 - Lendo e validando planilhas...")
    try:
        dados = FontePlanilhas(vendas, estoque, fornecedores).carregar()
    except SchemaError as exc:
        typer.secho(f"Erro de validação nos dados: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    typer.echo(f"   {len(dados.vendas)} vendas, {len(dados.estoque)} SKUs, {len(dados.fornecedores)} fornecedores.")

    typer.echo("2/4 - Calculando velocidade, cobertura e sugestões de compra...")
    hoje = dados.vendas["data"].max() + pd.Timedelta(days=1)
    resultado = analisar_skus(dados.vendas, dados.estoque, dados.fornecedores, hoje=hoje)

    n_criticos = (resultado.resumo["urgencia"] == "Crítico").sum()
    typer.echo(f"   {len(resultado.resumo)} SKUs analisados, {n_criticos} em risco crítico de ruptura.")

    typer.echo("3/4 - Gerando relatório em markdown...")
    modo = "via API da Anthropic" if _tem_api_key() else "mock (sem chamada de API)"
    typer.echo(f"   Modo: {modo}.")
    markdown = gerar_relatorio_markdown(resultado, hoje, modelo=modelo)

    typer.echo("4/4 - Salvando relatório...")
    saida_dir.mkdir(parents=True, exist_ok=True)
    nome_arquivo = f"relatorio_compras_{hoje.date().isoformat()}.md"
    caminho_saida = saida_dir / nome_arquivo
    caminho_saida.write_text(markdown, encoding="utf-8")

    typer.secho(f"Relatório salvo em: {caminho_saida}", fg=typer.colors.GREEN)


def _tem_api_key() -> bool:
    import os

    return bool(os.environ.get("ANTHROPIC_API_KEY"))


if __name__ == "__main__":
    app()
