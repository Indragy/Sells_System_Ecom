"""Confere previsão, estoque de segurança, ponto de pedido e quantidade do Alfred
contra um cálculo independente (fórmulas de livro, escritas aqui, sem importar
nada de cálculo do Alfred), em 4 casos fictícios.

Independente: demanda = média simples dos dias com histórico; σ = desvio
populacional diário; ES = z(95%)·σ·√LT (pouco histórico: pico·LT − média·LT);
PP = demanda·LT + ES; quantidade = máx(0, demanda·máx(30, LT) + ES − estoque) se
estoque ≤ PP, arredondada ao MOQ.
"""

from __future__ import annotations

import json
import math
import statistics
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

HOJE = date(2026, 12, 1)
CASOS = {
    "estavel_90d": {"vendas": [10] * 90, "estoque": 50, "lt": 10, "moq": 1},
    "pouco_historico_7d": {"vendas": [4] * 7, "estoque": 10, "lt": 7, "moq": 1},
    "intermitente_90d": {"vendas": [20 if d % 10 == 0 else 0 for d in range(90)], "estoque": 30, "lt": 10, "moq": 1},
    "sku_novo_sem_venda": {"vendas": [], "estoque": 0, "lt": 10, "moq": 10},
}


def independente(c: dict) -> dict:
    v = c["vendas"]
    if not v:
        return {"demanda": 0.0, "es": 0.0, "pp": 0.0, "qtd": 0, "obs": "sem venda: não há base para comprar"}
    media = statistics.mean(v)
    sigma = statistics.pstdev(v)
    es = 1.645 * sigma * math.sqrt(c["lt"]) if len(v) >= 30 else max(max(v) * c["lt"] - media * c["lt"], 0)
    pp = media * c["lt"] + es
    qtd = 0
    if c["estoque"] <= pp:
        qtd = max(0, math.ceil(media * max(30, c["lt"]) + es - c["estoque"]))
        qtd = max(qtd, c["moq"]) if qtd else 0
    return {"demanda": round(media, 2), "es": round(es, 1), "pp": round(pp, 1), "qtd": qtd}


def alfred(casos: dict) -> dict:
    import pandas as pd
    from analysis import analisar_skus
    from fontes import FontePlanilhas

    pasta = Path(tempfile.mkdtemp())
    vendas = ["data,sku,canal,quantidade,preco_unitario"]
    estoque = ["sku,produto,estoque_atual"]
    forn = ["sku,fornecedor,lead_time_dias,quantidade_minima_pedido,custo_unitario"]
    for nome, c in casos.items():
        n = len(c["vendas"])
        for i, q in enumerate(c["vendas"]):
            if q:
                vendas.append(f"{(HOJE - timedelta(days=n - i)).isoformat()},{nome},Mercado Livre,{q},50.00")
        estoque.append(f"{nome},{nome},{c['estoque']}")
        forn.append(f"{nome},Fornecedor,{c['lt']},{c['moq']},20.00")
    # SKU "âncora" para o período de vendas ter 90 dias (o Alfred mede a janela pelo arquivo todo).
    for i in range(90):
        vendas.append(f"{(HOJE - timedelta(days=90 - i)).isoformat()},ancora,Shopee,1,10.00")
    estoque.append("ancora,ancora,100")
    forn.append("ancora,Fornecedor,5,1,5.00")
    for nome, linhas in (("vendas.csv", vendas), ("estoque.csv", estoque), ("fornecedores.csv", forn)):
        (pasta / nome).write_text("\n".join(linhas) + "\n")
    dados = FontePlanilhas(pasta / "vendas.csv", pasta / "estoque.csv", pasta / "fornecedores.csv").carregar()
    res = analisar_skus(dados.vendas, dados.estoque, dados.fornecedores, hoje=pd.Timestamp(HOJE))
    linhas = {r["sku"]: r for r in res.resumo.to_dict("records")}
    saida = {}
    for nome in casos:
        r = linhas.get(nome, {})
        saida[nome] = {
            "demanda": None
            if r.get("previsao_demanda_diaria") is None
            else round(float(r["previsao_demanda_diaria"]), 2),
            "es": r.get("estoque_minimo"),
            "metodo_es": r.get("estoque_minimo_origem"),
            "pp": None if r.get("ponto_pedido") is None else round(float(r["ponto_pedido"]), 1),
            "qtd": r.get("quantidade_sugerida"),
            "metodo_previsao": r.get("metodo_previsao"),
            "confianca": r.get("confianca_previsao"),
        }
    return saida


def main() -> None:
    a = alfred(CASOS)
    relatorio = []
    for nome, c in CASOS.items():
        ind = independente(c)
        relatorio.append({"caso": nome, "independente": ind, "alfred": a[nome]})
        print(json.dumps(relatorio[-1], ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
