from __future__ import annotations

from decimal import Decimal

import pytest

from alfred.engine.taxas_canal import calcular_taxa_canal


def test_encontra_a_faixa_certa_para_mercado_livre_classico():
    taxa = calcular_taxa_canal("Mercado Livre Clássico", Decimal("50"))
    assert taxa.comissao_percentual == Decimal("0.13")
    assert taxa.taxa_fixa_reais == Decimal("6")
    assert taxa.vendedor_paga_frete_gratis is False


def test_faixa_acima_de_79_reais_tem_frete_gratis_obrigatorio():
    taxa = calcular_taxa_canal("Mercado Livre Clássico", Decimal("200"))
    assert taxa.vendedor_paga_frete_gratis is True
    assert taxa.taxa_fixa_reais == Decimal("0")


def test_shopee_produto_muito_barato_tem_comissao_de_50_porcento():
    taxa = calcular_taxa_canal("Shopee (CNPJ)", Decimal("5"))
    assert taxa.comissao_percentual == Decimal("0.5")


def test_valor_liquido_subtrai_comissao_e_taxa_fixa():
    taxa = calcular_taxa_canal("Mercado Livre Clássico", Decimal("50"))
    liquido = taxa.calcular_valor_liquido(Decimal("50"))
    # 50 - (50*0.13) - 6 = 50 - 6.5 - 6 = 37.5
    assert liquido == Decimal("37.5")


def test_canal_inexistente_levanta_erro_claro():
    with pytest.raises(ValueError, match="não está em canais_e_taxas.json"):
        calcular_taxa_canal("Canal Que Não Existe", Decimal("50"))
