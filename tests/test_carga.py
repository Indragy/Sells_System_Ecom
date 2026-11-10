"""Teste de carga do caminho completo (item 11 do plano pós-auditoria).

Cenário: 5.000 SKUs vendidos por 3 CNPJs (cada CNPJ com o seu depósito,
então o estoque tem 15.000 linhas), 90 dias de vendas (~180.000 linhas,
com pedidos duplicados e linhas inválidas de propósito) e 2 fornecedores
por SKU. Mede o mesmo caminho do chat: ler as 3 planilhas (CSV) ->
`carregar_dados` -> `analisar_skus` -> `montar_payload` -> conferência
do texto da IA (`validador_ia.validar_texto`).

TEMPO MÁXIMO (documentado em docs/DESEMPENHO.md): 60 segundos neste
cenário, em uma máquina de CI comum. O tempo medido aqui é gravado no
relatório do pytest (-s) para acompanhar a evolução.
"""
from __future__ import annotations

import io
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ai_report import _resumo_curto, montar_payload  # noqa: E402
from analysis import analisar_skus  # noqa: E402
from ingest import carregar_dados  # noqa: E402
from validador_ia import validar_texto  # noqa: E402

N_SKUS = 5_000
CNPJS = ("CNPJ 11.111.111/0001-11", "CNPJ 22.222.222/0001-22", "CNPJ 33.333.333/0001-33")
DIAS = 90
LIMITE_SEGUNDOS = float(os.environ.get("ALFRED_LIMITE_CARGA_SEGUNDOS", "60"))
HOJE = pd.Timestamp("2026-11-01")


def _gerar(seed: int = 7) -> tuple[str, str, str, int, int]:
    rng = np.random.default_rng(seed)
    skus = np.array([f"SKU{i:05d}" for i in range(N_SKUS)])

    # Estoque: 1 linha por SKU por CNPJ (depósito de cada CNPJ).
    estoque = pd.DataFrame(
        {
            "sku": np.repeat(skus, len(CNPJS)),
            "produto": np.repeat([f"Produto {i}" for i in range(N_SKUS)], len(CNPJS)),
            "estoque_atual": rng.integers(0, 300, size=N_SKUS * len(CNPJS)),
            "deposito": np.tile(CNPJS, N_SKUS),
            "categoria": "Geral",
        }
    )

    lead = rng.integers(5, 40, size=N_SKUS)
    fornecedores = pd.DataFrame(
        {
            "sku": np.concatenate([skus, skus]),
            "fornecedor": [f"Fornecedor {i % 80}" for i in range(N_SKUS)] + [f"Alternativo {i % 30}" for i in range(N_SKUS)],
            "lead_time_dias": np.concatenate([lead, lead + 7]),
            "quantidade_minima_pedido": rng.integers(10, 100, size=2 * N_SKUS),
            "custo_unitario": np.round(rng.uniform(5, 200, size=2 * N_SKUS), 2),
            "ativo": "sim",
        }
    )

    # Vendas: ~2 linhas por SKU por dia, em 3 canais, com id de pedido único.
    n = N_SKUS * DIAS * 2 // 5  # 180.000
    datas = (HOJE - pd.to_timedelta(rng.integers(1, DIAS + 1, size=n), unit="D")).strftime("%Y-%m-%d")
    vendas = pd.DataFrame(
        {
            "data": datas,
            "id_pedido": [f"P{i}" for i in range(n)],
            "sku": rng.choice(skus, size=n),
            "canal": rng.choice(["Mercado Livre", "Shopee", "Amazon"], size=n),
            "quantidade": rng.integers(1, 5, size=n),
            "preco_unitario": np.round(rng.uniform(20, 400, size=n), 2),
            "status_pedido": rng.choice(["Entregue", "Entregue", "Entregue", "Cancelado"], size=n),
        }
    )
    duplicadas = vendas.sample(500, random_state=1)
    invalidas = vendas.sample(50, random_state=2).assign(quantidade="abc")
    vendas = pd.concat([vendas, duplicadas, invalidas], ignore_index=True)
    return (
        vendas.to_csv(index=False),
        estoque.to_csv(index=False),
        fornecedores.to_csv(index=False),
        len(duplicadas),
        len(invalidas),
    )


def _buffer(texto: str, nome: str) -> io.BytesIO:
    b = io.BytesIO(texto.encode("utf-8"))
    b.name = nome
    return b


@pytest.mark.carga
def test_carga_5000_skus_3_cnpjs_dentro_do_tempo_maximo():
    vendas, estoque, fornecedores, n_dup, n_inv = _gerar()

    inicio = time.perf_counter()
    dados = carregar_dados(
        _buffer(vendas, "vendas.csv"), _buffer(estoque, "estoque.csv"), _buffer(fornecedores, "fornecedores.csv")
    )
    t_leitura = time.perf_counter() - inicio
    resultado = analisar_skus(dados.vendas, dados.estoque, dados.fornecedores, hoje=HOJE)
    t_analise = time.perf_counter() - inicio - t_leitura
    payload = montar_payload(resultado, HOJE)
    t_conferencia = time.perf_counter()
    conferencia = validar_texto(_resumo_curto(payload), payload)  # conferência do texto da IA (item 12)
    t_conferencia = time.perf_counter() - t_conferencia
    total = time.perf_counter() - inicio

    print(f"\n[carga] leitura {t_leitura:.1f}s | análise {t_analise:.1f}s | conferência IA {t_conferencia:.1f}s "
          f"| total {total:.1f}s (limite {LIMITE_SEGUNDOS:.0f}s)")
    assert conferencia.ok

    assert len(resultado.resumo) == N_SKUS
    assert len(payload["skus"]) == N_SKUS
    # Os 3 depósitos de cada SKU foram somados (nenhum CNPJ perdido).
    assert int(dados.estoque["estoque_fisico"].sum()) == int(pd.read_csv(io.StringIO(estoque))["estoque_atual"].sum())
    motivos = [r["motivo"] for r in dados.linhas_rejeitadas]
    assert sum("duplicado" in m for m in motivos) >= n_dup  # as amostras podem repetir o mesmo pedido
    assert sum("valor inválido em quantidade" in m for m in motivos) == n_inv
    assert total < LIMITE_SEGUNDOS, f"caminho completo levou {total:.1f}s (limite {LIMITE_SEGUNDOS:.0f}s)"
