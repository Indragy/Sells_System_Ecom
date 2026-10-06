from __future__ import annotations

from decimal import Decimal

import pytest

from alfred.engine.pedido_compra import DadosFornecedor, ItemPedido, gerar_pedido_compra_markdown


def _fornecedor():
    return DadosFornecedor(
        nome="Casa & Cozinha Importadora",
        contato="Juliana",
        whatsapp_ou_email="compras@exemplo.com",
        condicao_pagamento="30/60/90",
    )


def test_gera_markdown_com_cabecalho_e_itens():
    itens = [
        ItemPedido(
            sku="VYX-PAN-005",
            produto="Jogo de Panelas",
            quantidade=192,
            custo_unitario_reais=Decimal("89.90"),
        ),
    ]
    doc = gerar_pedido_compra_markdown(
        fornecedor=_fornecedor(),
        itens=itens,
        numero_pedido="PC-0001",
        comprador="Guilherme",
        empresa="VYROX",
    )
    assert "PC-0001" in doc
    assert "VYROX" in doc
    assert "Casa & Cozinha Importadora" in doc
    assert "VYX-PAN-005" in doc
    assert "192" in doc


def test_valor_total_soma_os_subtotais_dos_itens():
    itens = [
        ItemPedido(
            sku="A", produto="Produto A", quantidade=10, custo_unitario_reais=Decimal("5.00")
        ),
        ItemPedido(
            sku="B", produto="Produto B", quantidade=3, custo_unitario_reais=Decimal("20.00")
        ),
    ]
    doc = gerar_pedido_compra_markdown(
        fornecedor=_fornecedor(), itens=itens, numero_pedido="PC-0002", comprador="X", empresa="Y"
    )
    # 10*5 + 3*20 = 110.00
    assert "110.00" in doc


def test_sem_itens_levanta_erro_em_vez_de_gerar_pedido_vazio():
    with pytest.raises(ValueError):
        gerar_pedido_compra_markdown(
            fornecedor=_fornecedor(), itens=[], numero_pedido="PC-0003", comprador="X", empresa="Y"
        )


def test_campos_opcionais_do_fornecedor_ausentes_nao_quebram():
    fornecedor_minimo = DadosFornecedor(nome="Fornecedor Simples")
    itens = [
        ItemPedido(sku="A", produto="Produto A", quantidade=1, custo_unitario_reais=Decimal("1"))
    ]
    doc = gerar_pedido_compra_markdown(
        fornecedor=fornecedor_minimo,
        itens=itens,
        numero_pedido="PC-0004",
        comprador="X",
        empresa="Y",
    )
    assert "Fornecedor Simples" in doc
    assert "Contato" not in doc
