from __future__ import annotations

from decimal import Decimal

import pytest

from alfred.engine.cotacoes import PropostaCotacao, comparar_cotacoes


def test_custo_pousado_soma_preco_vezes_quantidade_e_frete():
    proposta = PropostaCotacao(
        fornecedor="Casa & Cozinha Importadora",
        preco_unitario_reais=Decimal("89.90"),
        quantidade=192,
        frete_total_reais=Decimal("0"),
        prazo_dias=35,
    )
    assert proposta.custo_pousado_total_reais == Decimal("89.90") * 192


def test_compara_e_escolhe_menor_custo_pousado_mesmo_com_preco_unitario_maior():
    # Preço unitário mais caro, mas sem frete: 90*10 + 0 = 900.
    preco_maior_sem_frete = PropostaCotacao(
        fornecedor="Casa & Cozinha Importadora",
        preco_unitario_reais=Decimal("90"),
        quantidade=10,
        frete_total_reais=Decimal("0"),
        prazo_dias=35,
    )
    # Preço unitário menor, mas o frete mais que compensa: 84*10 + 200 = 1040.
    preco_menor_frete_alto = PropostaCotacao(
        fornecedor="Importadora Delta (nova)",
        fornecedor_cadastrado=False,
        preco_unitario_reais=Decimal("84"),
        quantidade=10,
        frete_total_reais=Decimal("200"),
        prazo_dias=7,
    )

    resultado = comparar_cotacoes([preco_maior_sem_frete, preco_menor_frete_alto])

    assert resultado.melhor_proposta.fornecedor == "Casa & Cozinha Importadora"
    assert "custo pousado" in resultado.motivo.lower()


def test_fornecedor_nao_cadastrado_pode_vencer_a_cotacao():
    cadastrado = PropostaCotacao(
        fornecedor="Fornecedor de sempre",
        preco_unitario_reais=Decimal("100"),
        quantidade=10,
        frete_total_reais=Decimal("50"),
        prazo_dias=10,
    )
    novo = PropostaCotacao(
        fornecedor="Fornecedor novo",
        fornecedor_cadastrado=False,
        preco_unitario_reais=Decimal("90"),
        quantidade=10,
        frete_total_reais=Decimal("0"),
        prazo_dias=10,
    )
    resultado = comparar_cotacoes([cadastrado, novo])
    assert resultado.melhor_proposta.fornecedor == "Fornecedor novo"
    assert resultado.melhor_proposta.fornecedor_cadastrado is False


def test_empate_em_custo_pousado_desempata_pelo_menor_prazo():
    proposta_lenta = PropostaCotacao(
        fornecedor="A",
        preco_unitario_reais=Decimal("10"),
        quantidade=10,
        frete_total_reais=Decimal("0"),
        prazo_dias=20,
    )
    proposta_rapida = PropostaCotacao(
        fornecedor="B",
        preco_unitario_reais=Decimal("10"),
        quantidade=10,
        frete_total_reais=Decimal("0"),
        prazo_dias=5,
    )
    resultado = comparar_cotacoes([proposta_lenta, proposta_rapida])
    assert resultado.melhor_proposta.fornecedor == "B"
    assert "prazo" in resultado.motivo.lower()


def test_comparar_sem_propostas_levanta_erro_claro():
    with pytest.raises(ValueError):
        comparar_cotacoes([])
