"""Backtest independente da previsão do Alfred (dados fictícios, semente fixa).

3 conjuntos (2 anos de vendas diárias cada, fim em 31/12/2026):
- estavel:      40 SKUs, Poisson com média fixa por SKU;
- sazonal:      40 SKUs, dia da semana + Black Friday ×3 (3 dias antes a 1 depois) + Natal ×2 (10 dias antes);
- intermitente: 30 SKUs com venda esporádica (10% dos dias, 5–20 un.) + 10 SKUs novos (30 dias de histórico).

Origem móvel: a cada 14 dias entre 01/07 e 01/12/2026, prevê a demanda dos 30 dias
seguintes e compara com o realizado. Métodos:
- alfred:   forecast.prever_demanda_diaria (com contexto de sazonalidade e calendário) × 30;
- mm28:     média dos últimos 28 dias × 30;
- ano_ant:  soma dos mesmos 30 dias um ano antes (só se houver 1 ano de histórico).
Métricas por conjunto e por classe ABC (faturamento do treino): WAPE, MAPE (dias com
realizado > 0) e viés = Σ(prev − real)/Σreal.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

import forecast as fc  # noqa: E402

FIM = pd.Timestamp("2026-12-31")
DIAS = pd.date_range(FIM - pd.Timedelta(days=729), FIM, freq="D")
HORIZONTE = 30
CHECKPOINTS = pd.date_range("2026-07-01", "2026-12-01", freq="14D")
EVENTOS = fc.carregar_calendario_comercial(RAIZ / "data" / "calendario_comercial.json")


def _bf(ano):
    return fc.data_do_evento(next(e for e in EVENTOS if e.nome == "Black Friday"), ano)


def gerar(tipo: str, rng) -> pd.DataFrame:
    linhas = []
    if tipo in ("estavel", "sazonal"):
        for i in range(40):
            base = rng.uniform(1, 40)
            preco = rng.uniform(20, 200)
            fator = np.ones(len(DIAS))
            if tipo == "sazonal":
                fator *= np.where(DIAS.dayofweek >= 5, 0.7, 1.12)
                for ano in (2025, 2026):
                    bf = _bf(ano)
                    fator[(DIAS >= bf - pd.Timedelta(days=3)) & (DIAS <= bf + pd.Timedelta(days=1))] *= 3
                    natal = pd.Timestamp(f"{ano}-12-25")
                    fator[(DIAS >= natal - pd.Timedelta(days=10)) & (DIAS <= natal)] *= 2
            qtd = rng.poisson(base * fator)
            linhas += [(d, f"{tipo}-{i:02d}", q, preco) for d, q in zip(DIAS, qtd, strict=True) if q > 0]
    else:
        for i in range(30):
            preco = rng.uniform(20, 200)
            for d in DIAS:
                if rng.random() < 0.10:
                    linhas.append((d, f"interm-{i:02d}", int(rng.integers(5, 21)), preco))
        for i in range(
            10
        ):  # SKUs novos: só os últimos 30 dias antes de cada checkpoint têm venda (lançados em 01/06/2026)
            preco = rng.uniform(20, 200)
            base = rng.uniform(2, 15)
            for d in DIAS[DIAS >= pd.Timestamp("2026-06-01")]:
                q = rng.poisson(base)
                if q:
                    linhas.append((d, f"novo-{i:02d}", q, preco))
    df = pd.DataFrame(linhas, columns=["data", "sku", "quantidade", "preco_unitario"])
    df["canal"] = "Mercado Livre"
    return df


def abc(vendas_treino: pd.DataFrame) -> dict[str, str]:
    fat = (
        (vendas_treino["quantidade"] * vendas_treino["preco_unitario"])
        .groupby(vendas_treino["sku"])
        .sum()
        .sort_values(ascending=False)
    )
    acum_antes = fat.cumsum() / fat.sum() - fat / fat.sum()
    return {s: ("A" if a < 0.8 else "B" if a < 0.95 else "C") for s, a in acum_antes.items()}


def rodar(tipo: str, rng) -> list[dict]:
    vendas = gerar(tipo, rng)
    skus = sorted(vendas["sku"].unique())
    categoria = {s: tipo for s in skus}
    serie = (
        vendas.pivot_table(index="data", columns="sku", values="quantidade", aggfunc="sum")
        .reindex(DIAS, fill_value=0)
        .fillna(0)
    )
    resultados = []
    for cp in CHECKPOINTS:
        treino = vendas[vendas["data"] < cp]
        classes = abc(treino)
        contexto = fc.calcular_contexto_previsao(treino, categoria, cp, EVENTOS)
        janela = serie.loc[cp : cp + pd.Timedelta(days=HORIZONTE - 1)]
        for sku in skus:
            hist = treino[treino["sku"] == sku]
            if hist.empty:
                continue
            real = float(janela[sku].sum())
            prev_alfred = (
                fc.prever_demanda_diaria(hist, cp, categoria=tipo, contexto=contexto, para_compra=True).previsao_central
                * HORIZONTE
            )
            ult28 = serie.loc[cp - pd.Timedelta(days=28) : cp - pd.Timedelta(days=1), sku]
            prev_mm = float(ult28.mean()) * HORIZONTE
            inicio_hist = hist["data"].min()
            ano_ant = None
            if (cp - inicio_hist).days >= 365:
                lj = serie.loc[cp - pd.Timedelta(days=365) : cp - pd.Timedelta(days=365 - HORIZONTE + 1), sku]
                ano_ant = float(lj.sum())
            resultados.append(
                {
                    "tipo": tipo,
                    "checkpoint": cp.date().isoformat(),
                    "sku": sku,
                    "abc": classes.get(sku, "C"),
                    "novo": sku.startswith("novo"),
                    "real": real,
                    "alfred": prev_alfred,
                    "mm28": prev_mm,
                    "ano_ant": ano_ant,
                }
            )
    return resultados


def metricas(df: pd.DataFrame, col: str) -> dict:
    d = df[df[col].notna()]
    if d.empty or d["real"].sum() == 0:
        return {"wape": None, "mape": None, "vies": None, "n": 0}
    erro = (d[col] - d["real"]).abs()
    pos = d[d["real"] > 0]
    return {
        "wape": round(100 * erro.sum() / d["real"].sum(), 1),
        "mape": round(100 * ((pos[col] - pos["real"]).abs() / pos["real"]).mean(), 1) if len(pos) else None,
        "vies": round(100 * (d[col] - d["real"]).sum() / d["real"].sum(), 1),
        "n": len(d),
    }


def main() -> None:
    rng = np.random.default_rng(7)
    todos = pd.DataFrame([r for t in ("estavel", "sazonal", "intermitente") for r in rodar(t, rng)])
    saida = []
    grupos = [("tipo", t) for t in todos["tipo"].unique()]
    for _, tipo in grupos:
        d = todos[todos["tipo"] == tipo]
        recortes = [("todos", d)] + [(f"ABC={c}", d[d["abc"] == c]) for c in "ABC"]
        if tipo == "intermitente":
            recortes += [("SKU novo", d[d["novo"]]), ("intermitente puro", d[~d["novo"]])]
        if tipo == "sazonal":
            bf_janela = d[
                d["checkpoint"].isin(["2026-11-04", "2026-11-18", "2026-12-02"])
                | d["checkpoint"].str.startswith("2026-11")
            ]
            recortes.append(("checkpoints de novembro (BF/Natal no horizonte)", bf_janela))
        for nome, r in recortes:
            linha = {"conjunto": tipo, "recorte": nome}
            for m in ("alfred", "mm28", "ano_ant"):
                linha[m] = metricas(r, m)
            saida.append(linha)
            print(json.dumps(linha, ensure_ascii=False))
    (Path(__file__).parent / "logs" / "backtest_previsao.json").write_text(
        json.dumps(saida, ensure_ascii=False, indent=2)
    )
    todos.to_csv(Path(__file__).parent / "logs" / "backtest_previsao_detalhe.csv", index=False)


if __name__ == "__main__":
    main()
