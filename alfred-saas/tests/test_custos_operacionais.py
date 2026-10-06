from __future__ import annotations

from decimal import Decimal

from alfred.engine.custos_operacionais import (
    DespesaFixa,
    calcular_despesas_fixas_mensais,
    calcular_saldo_real_apos_compras,
    classificar_saude_financeira_real,
)


def test_soma_despesas_fixas():
    despesas = [
        DespesaFixa(nome="Aluguel", valor_mensal_reais=Decimal("2500")),
        DespesaFixa(nome="Folha + encargos", valor_mensal_reais=Decimal("7000")),
    ]
    assert calcular_despesas_fixas_mensais(despesas) == Decimal("9500")


def test_soma_despesas_fixas_vazia_e_zero():
    assert calcular_despesas_fixas_mensais([]) == Decimal(0)


def test_saldo_real_subtrai_despesa_fixa_do_saldo_ja_calculado():
    saldo = calcular_saldo_real_apos_compras(
        saldo_projetado_apos_compras_reais=Decimal("10000"),
        despesas_fixas_mensais_reais=Decimal("9500"),
    )
    assert saldo == Decimal("500")


def test_saude_financeira_real_pode_ser_deficit_mesmo_com_saldo_de_compras_positivo():
    # Este é exatamente o caso que a lacuna original escondia: compra
    # sugerida parece saudável (saldo positivo contra COGS), mas a
    # empresa como um todo está no vermelho quando entra a despesa fixa.
    saldo_so_compras = Decimal("3000")  # "saudável" olhando só COGS
    despesas_fixas = Decimal("9500")
    saldo_real = calcular_saldo_real_apos_compras(saldo_so_compras, despesas_fixas)
    assert saldo_real < 0
    assert classificar_saude_financeira_real(saldo_real) == "deficit"


def test_saude_financeira_real_superavit_quando_saldo_positivo():
    saldo_real = calcular_saldo_real_apos_compras(Decimal("20000"), Decimal("9500"))
    assert classificar_saude_financeira_real(saldo_real) == "superavit"
