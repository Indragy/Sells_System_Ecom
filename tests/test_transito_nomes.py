"""Auditoria de 10/11/2026, achado 3: a coluna 'unidades_em_transito' da
planilha de estoque do dono era ignorada em silêncio (compra em dobro)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from analysis import analisar_skus  # noqa: E402
from ingest import carregar_dados  # noqa: E402
from tests.test_importacao_robusta import HOJE, _arquivo, _vendas_csv  # noqa: E402

FORN = "fornecedor,sku,custo_unitario,prazo_entrega_dias,pedido_minimo,prazo_pagamento_dias\nF1,A,20.0,15,10,30\n"


def _estoque(coluna):
    return f"sku,descricao,quantidade_estoque,estoque_minimo,custo_unitario,{coluna}\nA,Fone,10,0,20.0,100\n"


def test_unidades_em_transito_entra_na_posicao_e_evita_compra_em_dobro():
    dados = carregar_dados(_arquivo(_vendas_csv(), "vendas.csv"), _arquivo(_estoque("unidades_em_transito"), "estoque.csv"),
                           _arquivo(FORN, "fornecedores.csv"))
    linha = analisar_skus(dados.vendas, dados.estoque, dados.fornecedores, hoje=HOJE).resumo.iloc[0]
    assert linha["estoque_em_transito"] == 100 and linha["posicao_estoque"] == 110
    # 2/dia x 15 dias de prazo = ponto de pedido 30; posição 110 > 30 -> não comprar
    assert linha["quantidade_sugerida"] == 0


def test_coluna_parecida_com_transito_nao_reconhecida_gera_aviso():
    dados = carregar_dados(_arquivo(_vendas_csv(), "vendas.csv"), _arquivo(_estoque("transito_fornecedor_x"), "estoque.csv"),
                           _arquivo(FORN, "fornecedores.csv"))
    assert any("transito_fornecedor_x" in a and "ignorad" in a for a in dados.avisos)
