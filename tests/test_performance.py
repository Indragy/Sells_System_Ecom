"""Teste de performance de `analisar_skus` com volume sintético grande.

Alvo definido na Fase 1 do Alfred (auditoria + plano aprovados): 3.000
SKUs e 45.000 linhas de venda processados em menos de 5 segundos. Antes
da otimização (eliminação de `iterrows()`/filtros repetidos por SKU em
`src/analysis.py`), o mesmo volume levava ~50 segundos.
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import numpy as np
import pandas as pd

from analysis import analisar_skus  # noqa: E402

N_SKUS = 3_000
N_VENDAS = 45_000
LIMITE_SEGUNDOS = 5.0


def _gerar_dados_sinteticos(seed: int = 42):
    rng = np.random.default_rng(seed)
    skus = [f"SKU{i:05d}" for i in range(N_SKUS)]

    estoque = pd.DataFrame(
        {
            "sku": skus,
            "produto": [f"Produto {i}" for i in range(N_SKUS)],
            "estoque_atual": rng.integers(0, 500, size=N_SKUS),
            "estoque_minimo": rng.integers(0, 50, size=N_SKUS),
            "deposito": "Central",
        }
    )

    lead_time_dias = rng.integers(3, 30, size=N_SKUS)
    fornecedores = pd.DataFrame(
        {
            "sku": skus,
            "fornecedor": [f"Fornecedor {i % 50}" for i in range(N_SKUS)],
            "lead_time_dias": lead_time_dias,
            "lead_time_maximo_dias": lead_time_dias + rng.integers(0, 10, size=N_SKUS),
            "quantidade_minima_pedido": rng.integers(10, 200, size=N_SKUS),
            "custo_unitario": rng.uniform(5.0, 200.0, size=N_SKUS),
            "ativo": True,
        }
    )

    hoje = pd.Timestamp("2026-10-19")
    datas = hoje - pd.to_timedelta(rng.integers(0, 60, size=N_VENDAS), unit="D")
    vendas = pd.DataFrame(
        {
            "data": datas,
            "sku": rng.choice(skus, size=N_VENDAS),
            "canal": rng.choice(["Mercado Livre", "Shopee"], size=N_VENDAS),
            "quantidade": rng.integers(1, 10, size=N_VENDAS),
            "preco_unitario": rng.uniform(10.0, 300.0, size=N_VENDAS),
        }
    )

    return vendas, estoque, fornecedores, hoje


def test_analisar_skus_3000_skus_45000_vendas_em_menos_de_5_segundos():
    vendas, estoque, fornecedores, hoje = _gerar_dados_sinteticos()

    inicio = time.perf_counter()
    resultado = analisar_skus(vendas, estoque, fornecedores, hoje=hoje)
    duracao = time.perf_counter() - inicio

    assert len(resultado.resumo) == N_SKUS
    assert duracao < LIMITE_SEGUNDOS, f"analisar_skus levou {duracao:.2f}s (limite: {LIMITE_SEGUNDOS}s)"


def test_previsao_pior_caso_2_anos_categorias_promocoes_e_estoque_de_seguranca_calculado():
    """Fase 2: mesmo volume (3.000 SKUs, 45.000 linhas), mas no cenário
    mais caro para a previsão — 2 anos de histórico (sazonalidade anual e
    datas comerciais medidas), categorias, coluna de promoção e estoque de
    segurança calculado (sem `estoque_minimo`) — continua abaixo de 5 s."""
    vendas, estoque, fornecedores, hoje = _gerar_dados_sinteticos(seed=7)
    rng = np.random.default_rng(7)
    vendas["data"] = hoje - pd.to_timedelta(rng.integers(1, 730, size=N_VENDAS), unit="D")
    vendas["em_promocao"] = pd.array(rng.random(N_VENDAS) < 0.1, dtype="boolean")
    estoque["categoria"] = [f"Categoria {i % 12}" for i in range(N_SKUS)]
    estoque["estoque_minimo"] = pd.array([pd.NA] * N_SKUS, dtype="Int64")

    inicio = time.perf_counter()
    resultado = analisar_skus(vendas, estoque, fornecedores, hoje=hoje)
    duracao = time.perf_counter() - inicio

    assert resultado.metodo_demanda == "previsao"
    assert len(resultado.resumo) == N_SKUS
    assert duracao < LIMITE_SEGUNDOS, f"analisar_skus (previsão, 2 anos) levou {duracao:.2f}s (limite: {LIMITE_SEGUNDOS}s)"
