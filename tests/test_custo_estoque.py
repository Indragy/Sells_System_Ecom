"""Pergunta 5 da auditoria de 10/11/2026: o custo_unitario da planilha de
estoque era descartado. Agora vale para o dinheiro parado em estoque (é o
custo que a empresa pagou); a compra continua no preço do fornecedor."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from analysis import analisar_skus  # noqa: E402
from ingest import carregar_dados  # noqa: E402
from tests.test_importacao_robusta import HOJE, _arquivo, _vendas_csv  # noqa: E402

FORN = "fornecedor,sku,custo_unitario,prazo_entrega_dias,pedido_minimo\nF1,A,20.0,15,10\n"


def _analisar(estoque):
    dados = carregar_dados(_arquivo(_vendas_csv(), "vendas.csv"), _arquivo(estoque, "estoque.csv"),
                           _arquivo(FORN, "fornecedores.csv"))
    return dados, analisar_skus(dados.vendas, dados.estoque, dados.fornecedores, hoje=HOJE).resumo.iloc[0]


def test_custo_da_planilha_de_estoque_vale_para_o_dinheiro_parado():
    dados, x = _analisar("sku,descricao,quantidade_estoque,custo_unitario,deposito\nA,Fone,10,30.0,Galpão\nA,Fone,30,34.0,Full ML\n")
    # custo médio ponderado pelos depósitos: (10x30 + 30x34) / 40 = 33
    assert x["valor_em_estoque_reais"] == pytest.approx(40 * 33.0)
    assert x["origem_custo_estoque"] == "planilha de estoque"
    assert x["custo_total_unitario"] == pytest.approx(20.0)  # a compra continua no preço do fornecedor


def test_sem_custo_na_planilha_de_estoque_usa_o_do_fornecedor():
    _, x = _analisar("sku,descricao,quantidade_estoque\nA,Fone,10\n")
    assert x["valor_em_estoque_reais"] == pytest.approx(10 * 20.0)
    assert x["origem_custo_estoque"] == "fornecedor"
