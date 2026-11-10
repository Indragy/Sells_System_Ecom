"""Item 18: interface FonteDeDados, com a planilha como 1ª implementação."""
from __future__ import annotations

import io
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from fontes import FonteDeDados, FontePlanilhas, carregar_tabelas_canonicas  # noqa: E402
from ingest import carregar_dados  # noqa: E402

DADOS = Path(__file__).resolve().parent.parent / "data"


def test_fonte_planilhas_cumpre_o_contrato_e_da_o_mesmo_resultado_do_ingest():
    fonte = FontePlanilhas(DADOS / "vendas.csv", DADOS / "estoque.csv", DADOS / "fornecedores.csv")
    assert isinstance(fonte, FonteDeDados)
    via_fonte = fonte.carregar()
    direto = carregar_dados(DADOS / "vendas.csv", DADOS / "estoque.csv", DADOS / "fornecedores.csv")
    pd.testing.assert_frame_equal(via_fonte.vendas, direto.vendas)
    pd.testing.assert_frame_equal(via_fonte.estoque, direto.estoque)


def test_tabelas_de_api_passam_pela_mesma_validacao_das_planilhas():
    vendas = pd.DataFrame([
        {"data": "2026-10-01", "id_pedido": "1", "sku": "A", "canal": "Mercado Livre", "quantidade": 2, "preco_unitario": 10},
        {"data": "2026-10-01", "id_pedido": "1", "sku": "A", "canal": "Mercado Livre", "quantidade": 2, "preco_unitario": 10},
        {"data": "2026-10-02", "id_pedido": "2", "sku": "A", "canal": "Mercado Livre", "quantidade": -1, "preco_unitario": 10},
    ])
    estoque = pd.DataFrame([
        {"sku": "A", "produto": "A", "estoque_atual": 5, "deposito": "Galpão", "categoria": "x"},
        {"sku": "A", "produto": "A", "estoque_atual": 7, "deposito": "Full ML", "categoria": "x"},
    ])
    forn = io.BytesIO(b"sku,fornecedor,lead_time_dias,quantidade_minima_pedido,custo_unitario\nA,F,10,1,5\n")
    forn.name = "fornecedores.csv"
    dados = carregar_tabelas_canonicas(vendas, estoque, forn, "mercado_livre")
    assert len(dados.vendas) == 1  # duplicado contado 1x, negativo rejeitado
    assert int(dados.estoque.iloc[0]["estoque_full"]) == 7 and int(dados.estoque.iloc[0]["estoque_fisico"]) == 12
    assert {r["planilha"] for r in dados.linhas_rejeitadas} == {"vendas_mercado_livre.csv"}
