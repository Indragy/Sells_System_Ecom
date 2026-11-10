"""Auditoria independente de 10/11/2026, P1: a taxa usada nas contas era
max(previsão, média 30 d) e a previsão multiplicava fatores sem teto
(dia da semana de HOJE aplicado a uma compra de semanas; 'sazonalidade do
mês' estimada com menos de 1 ano). Resultado: até 2,5x a média e compra em
excesso."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "avaliacao"))

from testes_alfred import estoque_linha, forn_linha, rodar, vendas_constantes  # noqa: E402

from analysis import analisar_skus  # noqa: E402


def _cenario_aleatorio(seed=42, n=60):
    hoje = pd.Timestamp("2026-11-10")
    rng = np.random.default_rng(seed)
    vendas, estoque, forn = [], [], []
    for k in range(n):
        sku = f"S{k:03d}"
        p, lam = rng.uniform(0.35, 0.95), rng.uniform(1, 8)
        for i in range(1, 121):
            if rng.random() < p:
                vendas.append({"data": hoje - pd.Timedelta(days=i), "sku": sku, "canal": "Shopee",
                               "quantidade": 1 + rng.poisson(lam), "preco_unitario": 50.0})
        estoque.append({"sku": sku, "produto": sku, "estoque_atual": int(rng.integers(0, 300)), "estoque_minimo": pd.NA,
                        "deposito": "Central", "categoria": "Geral"})
        forn.append({"sku": sku, "fornecedor": "F1", "lead_time_dias": 15, "lead_time_maximo_dias": 15,
                     "quantidade_minima_pedido": 1, "custo_unitario": 10.0, "ativo": True})
    v = pd.DataFrame(vendas)
    v["sku"] = v["sku"].astype("string")
    v["canal"] = v["canal"].astype("string")
    e = pd.DataFrame(estoque)
    e["estoque_minimo"] = e["estoque_minimo"].astype("Int64")
    return analisar_skus(v, e, pd.DataFrame(forn), hoje=hoje).resumo


def test_taxa_usada_nunca_passa_de_125_por_cento_do_piso_sem_evento():
    r = _cenario_aleatorio()
    assert (r["velocidade_referencia"] <= r["piso_previsao"].astype(float) * 1.25 + 1e-3).all()  # piso exibido com 4 casas
    razao = r["velocidade_referencia"] / r["media_30d"].astype(float)
    # Acima de 1,3x a média de 30 dias, só com alta sustentada (14 d >= 1,2x a de 30 d).
    acima = r[razao > 1.3]
    assert (acima["origem_piso_previsao"] == "tendência (alta sustentada)").all()


def test_sazonalidade_do_mes_exige_um_ano_de_historico():
    r = _cenario_aleatorio()
    assert all(f.get("sazonal_anual", 1.0) == 1.0 for f in r["fatores_previsao"])


def test_dia_da_semana_de_hoje_nao_pesa_na_taxa_da_compra():
    r = _cenario_aleatorio()
    assert all(f.get("sazonal_semanal", 1.0) == 1.0 for f in r["fatores_previsao"])


def test_demanda_intermitente_estavel_segue_a_regra_de_referencia():
    # 10 un em dia sim, dia não = 5/dia; estoque 100, LT 15 -> cobertura 20 > 15: não comprar
    v = vendas_constantes("I1", 10)
    v = [x for i, x in enumerate(v) if i % 2]
    res, _, erro = rodar(v, [estoque_linha("I1", 100, minimo=0)], [forn_linha("I1", lt=15, moq=1)])
    x = res.resumo.iloc[0]
    assert x["quantidade_sugerida"] == 0 and x["velocidade_referencia"] <= 5 * 1.25
