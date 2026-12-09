"""Taxa de compra do Alfred vs. média móvel de 28 dias em várias datas de análise (DADOS SIMULADOS).

Para cada data: corta as vendas antes dela, roda `analisar_skus` (com o calendário da API) e
compara `velocidade_referencia` × 30 com a demanda REAL dos 30 dias seguintes (gabarito).
Uso: python simulacao/gerar_loja.py && python simulacao/backtest_origens.py
Limite: o estoque informado é o de 01/12 em todas as datas (só afeta a censura de ruptura).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parent / "src"))

from analysis import analisar_skus  # noqa: E402
from fontes import FontePlanilhas  # noqa: E402
from forecast import carregar_calendario_comercial  # noqa: E402

ORIGENS = ["2026-03-01", "2026-04-20", "2026-07-01", "2026-09-01", "2026-11-01", "2026-11-15", "2026-12-01"]
ENT, GAB = AQUI / "dados" / "entrada", AQUI / "dados" / "gabarito"


def main() -> None:
    dados = FontePlanilhas(ENT / "vendas.csv", ENT / "estoque.csv", ENT / "fornecedores.csv").carregar()
    eventos = carregar_calendario_comercial(AQUI.parent / "data" / "calendario_comercial.json")
    real = pd.read_csv(GAB / "demanda_real.csv", parse_dates=["data"])
    linhas = []
    for o in map(pd.Timestamp, ORIGENS):
        vendas = dados.vendas[dados.vendas.data < o]
        estoque = dados.estoque[dados.estoque.sku.isin(vendas.sku.unique())]
        res = analisar_skus(vendas, estoque, dados.fornecedores, hoje=o, eventos_comerciais=eventos).resumo
        res = res.set_index("sku")
        r30 = real[(real.data >= o) & (real.data < o + pd.Timedelta(days=30))].groupby("sku").demanda_real.sum()
        ult = vendas[vendas.data >= o - pd.Timedelta(days=28)].groupby("sku").quantidade.sum()
        prim = vendas.groupby("sku").data.min()
        dias = ((o - prim).dt.days.clip(1, 28)).reindex(res.index)
        a = r30.reindex(res.index).fillna(0)
        alf = res.velocidade_referencia * 30
        mm = ult.reindex(res.index).fillna(0) / dias * 30
        linhas.append({
            "data": o.date(), "skus": len(res),
            "wape_alfred": round(100 * (alf - a).abs().sum() / a.sum(), 1),
            "wape_mm28": round(100 * (mm - a).abs().sum() / a.sum(), 1),
            "vies_alfred": round(100 * (alf - a).sum() / a.sum(), 1),
            "vies_mm28": round(100 * (mm - a).sum() / a.sum(), 1),
        })
    df = pd.DataFrame(linhas)
    print("DADOS SIMULADOS\n" + df.to_string(index=False))
    print(f"média: WAPE Alfred {df.wape_alfred.mean():.1f} | MM28 {df.wape_mm28.mean():.1f}")


if __name__ == "__main__":
    main()
