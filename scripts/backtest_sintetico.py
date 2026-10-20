"""
Roda o backtest comparativo (baseline × previsão) em dados SINTÉTICOS com
padrões conhecidos (src/dados_sinteticos.py) e grava o relatório em HTML,
XLSX e CSV em docs/backtest/.

Dois cenários:
- "sazonal": período avaliado em novembro–dezembro (Black Friday + fim de ano);
- "comum": período avaliado em agosto–setembro (sem pico sazonal forte).

Rode com: python scripts/backtest_sintetico.py
Para dados reais: python scripts/backtest_sintetico.py --vendas v.csv --estoque e.csv --fornecedores f.csv
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from backtest import comparar_metodos  # noqa: E402
from calendario_comercial import carregar_calendario  # noqa: E402
from dados_sinteticos import gerar_historico_sintetico  # noqa: E402
from ingest import carregar_dados  # noqa: E402
from relatorio_backtest import gerar_csv, gerar_html, gerar_xlsx  # noqa: E402

CENARIOS = {
    "sazonal": pd.Timestamp("2027-01-01"),
    "comum": pd.Timestamp("2026-10-01"),
}


def _gravar(resultado, nome: str, titulo: str, destino: Path) -> None:
    destino.mkdir(parents=True, exist_ok=True)
    (destino / f"{nome}.html").write_text(gerar_html(resultado, titulo), encoding="utf-8")
    (destino / f"{nome}.xlsx").write_bytes(gerar_xlsx(resultado))
    (destino / f"{nome}.csv").write_bytes(gerar_csv(resultado))
    t = resultado.total
    print(
        f"{nome}: {'APROVADA' if resultado.aprovado else 'REPROVADA'} | WAPE {t['wape_baseline']:.1%} -> "
        f"{t['wape_previsao']:.1%} | rupturas {t['dias_ruptura_baseline']:.0f} -> {t['dias_ruptura_previsao']:.0f} | "
        f"ganho R$ {t['ganho_total_reais']:,.2f} | piorou em {t['n_skus_piorou']}/{t['n_skus']} SKUs"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--vendas")
    parser.add_argument("--estoque")
    parser.add_argument("--fornecedores")
    parser.add_argument("--origens", type=int, default=8)
    parser.add_argument("--destino", default=str(ROOT / "docs" / "backtest"))
    args = parser.parse_args()
    destino = Path(args.destino)
    calendario = carregar_calendario()

    if args.vendas:
        dados = carregar_dados(args.vendas, args.estoque, args.fornecedores)
        hoje = dados.vendas["data"].max().normalize() + pd.Timedelta(days=1)
        resultado = comparar_metodos(
            dados.vendas, dados.estoque, dados.fornecedores, hoje, n_origens=args.origens, calendario=calendario
        )
        _gravar(resultado, "backtest_dados_reais", "Backtest — dados reais — baseline × previsão", destino)
        return

    for nome, hoje in CENARIOS.items():
        d = gerar_historico_sintetico(hoje=hoje, seed=42)
        resultado = comparar_metodos(
            d.vendas, d.estoque, d.fornecedores, d.hoje, n_origens=args.origens, demanda=d.demanda,
            calendario=calendario,
        )
        _gravar(resultado, f"backtest_sintetico_{nome}", f"Backtest sintético ({nome}) — baseline × previsão", destino)


if __name__ == "__main__":
    main()
