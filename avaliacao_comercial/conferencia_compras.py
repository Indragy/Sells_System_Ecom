"""Lente C: confere o Alfred (analisar_skus, o mesmo caminho do chat) contra contas
feitas aqui à mão, em casos fictícios de 90 dias de venda constante (sem ruído,
para isolar a regra de reposição da previsão).

Conta independente (fórmulas declaradas):
  demanda d = venda diária constante; ES = 0 (desvio zero) salvo quando informado;
  cobertura = posição ÷ d; PP = d·LT + ES; posição = estoque + em trânsito;
  comprar se posição ≤ PP: Q = d·máx(30, LT) + ES − posição, sobe ao MOQ e ao múltiplo de caixa.
"""

from __future__ import annotations

import json
import math
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "src"))

HOJE = date(2026, 12, 1)
CASOS = [
    # nome, venda/dia, estoque, em trânsito, LT, MOQ, caixa, depósito
    ("simples", 10, 50, 0, 10, 1, 1, "Próprio"),
    ("moq_alto", 10, 50, 0, 10, 400, 1, "Próprio"),
    ("caixa_12", 10, 50, 0, 10, 1, 12, "Próprio"),
    ("em_transito", 10, 50, 80, 10, 1, 1, "Próprio"),
    ("lt_maior_30", 5, 100, 0, 45, 1, 1, "Próprio"),
    ("estoque_folgado", 10, 400, 0, 10, 1, 1, "Próprio"),
]


def independente(d, est, trans, lt, moq, cx):
    pos = est + trans
    pp = d * lt
    cob = pos / d
    q = 0
    if pos <= pp:
        q = math.ceil(max(d * max(30, lt) - pos, moq))
        q = math.ceil(q / cx) * cx
    return {"cobertura": round(cob, 1), "pp": pp, "qtd": q}


def main() -> None:
    from analysis import analisar_skus
    from fontes import FontePlanilhas

    pasta = Path(tempfile.mkdtemp())
    v = ["data,sku,canal,quantidade,preco_unitario"]
    e = ["sku,produto,estoque_atual,em_transito,deposito"]
    f = ["sku,fornecedor,lead_time_dias,quantidade_minima_pedido,multiplo_caixa,custo_unitario"]
    for nome, d, est, trans, lt, moq, cx, dep in CASOS:
        for i in range(90):
            v.append(f"{(HOJE - timedelta(days=90 - i)).isoformat()},{nome},Mercado Livre,{d},50.00")
        e.append(f"{nome},{nome},{est},{trans},{dep}")
        f.append(f"{nome},Forn,{lt},{moq},{cx},20.00")
    for arq, linhas in (("vendas.csv", v), ("estoque.csv", e), ("fornecedores.csv", f)):
        (pasta / arq).write_text("\n".join(linhas) + "\n")
    dados = FontePlanilhas(pasta / "vendas.csv", pasta / "estoque.csv", pasta / "fornecedores.csv").carregar()
    res = analisar_skus(dados.vendas, dados.estoque, dados.fornecedores, hoje=pd.Timestamp(HOJE))
    linhas = {r["sku"]: r for r in res.resumo.to_dict("records")}
    divergencias = 0
    for nome, d, est, trans, lt, moq, cx, _ in CASOS:
        ind = independente(d, est, trans, lt, moq, cx)
        r = linhas[nome]
        alf = {
            "cobertura": r.get("cobertura_com_transito_dias") or r.get("cobertura_dias"),
            "pp": r.get("ponto_pedido"),
            "qtd": r.get("quantidade_sugerida"),
            "es": r.get("estoque_minimo"),
            "previsao": r.get("previsao_demanda_diaria"),
        }
        bate = ind["qtd"] == alf["qtd"] and abs(float(alf["pp"]) - ind["pp"]) < 0.6
        divergencias += not bate
        print(
            json.dumps(
                {"caso": nome, "bate": bate, "independente": ind, "alfred": alf}, ensure_ascii=False, default=str
            )
        )
    print(f"divergências: {divergencias} de {len(CASOS)}")


if __name__ == "__main__":
    main()
