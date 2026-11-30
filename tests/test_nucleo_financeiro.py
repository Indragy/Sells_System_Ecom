"""Núcleo financeiro (src/nucleo_financeiro.py): cada conta conferida à mão."""

from __future__ import annotations

import pytest

from nucleo_financeiro import (
    CustosVenda,
    cobertura_dias,
    custo_desembarcado_unitario,
    giro,
    lucro_unitario_real,
    margem_percentual,
    payback_lote_dias,
    ponto_equilibrio_lote,
    projetar_fluxo_caixa_semanal,
    receita_liquida_unitaria,
    roi_percentual,
)

CUSTOS = CustosVenda(
    comissao_percentual=14,
    taxa_fixa_pedido=5,
    frete_subsidiado=3,
    imposto_venda_percentual=6,
    embalagem=1,
    cac=2,
    provisao_devolucao_percentual=2,
)


def test_custo_desembarcado_soma_tudo_e_divide_pela_quantidade():
    # 100 × R$10 + frete 200 + impostos 150 + taxas 50 = 1.400 / 100 = 14
    assert custo_desembarcado_unitario(100, 10, 200, 150, 50) == pytest.approx(14.0)


def test_custo_desembarcado_sem_extras_e_o_preco():
    assert custo_desembarcado_unitario(7, 12.5) == pytest.approx(12.5)


@pytest.mark.parametrize("quantidade", [0, -1, None])
def test_custo_desembarcado_recusa_quantidade_invalida(quantidade):
    with pytest.raises(ValueError):
        custo_desembarcado_unitario(quantidade, 10)


def test_custo_desembarcado_recusa_valor_negativo():
    with pytest.raises(ValueError):
        custo_desembarcado_unitario(10, 10, frete_entrada_total=-1)


def test_lucro_unitario_real_desconta_cada_parcela():
    # preço 100: comissão 14 + fixa 5 + frete 3 + imposto 6 + emb 1 + cac 2 + devolução 2 = 33; custo 40
    r = lucro_unitario_real(100, 40, CUSTOS)
    assert r["lucro_unitario"] == pytest.approx(27.0)
    assert r["deducoes"]["comissao"] == pytest.approx(14.0)
    assert r["deducoes"]["provisao_devolucao"] == pytest.approx(2.0)
    assert r["margem_percentual"] == pytest.approx(27.0)
    assert r["roi_percentual"] == pytest.approx(67.5)


def test_lucro_pode_ser_negativo():
    assert lucro_unitario_real(30, 40, CUSTOS)["lucro_unitario"] < 0


def test_receita_liquida_nao_inclui_custo_da_mercadoria():
    assert receita_liquida_unitaria(100, CUSTOS) == pytest.approx(67.0)


def test_percentual_acima_de_100_e_recusado():
    with pytest.raises(ValueError):
        lucro_unitario_real(100, 10, CustosVenda(comissao_percentual=120))


def test_margem_e_roi_sem_denominador_sao_none():
    assert margem_percentual(5, 0) is None
    assert roi_percentual(5, 0) is None
    assert margem_percentual(25, 100) == pytest.approx(25)
    assert roi_percentual(25, 50) == pytest.approx(50)


def test_cobertura_e_giro():
    assert cobertura_dias(300, 10) == pytest.approx(30)
    assert cobertura_dias(300, 0) is None
    assert giro(600, 200) == pytest.approx(3)
    assert giro(600, 0) is None


def test_ponto_de_equilibrio_arredonda_para_cima():
    # 1.000 investidos, cada venda deixa 30 -> 34 unidades (33,33 não paga)
    assert ponto_equilibrio_lote(1000, 30) == 34
    assert ponto_equilibrio_lote(900, 30) == 30
    assert ponto_equilibrio_lote(1000, 0) is None
    assert ponto_equilibrio_lote(1000, -5) is None


def test_payback_considera_chegada_venda_repasse_e_prazo_de_pagamento():
    # equilíbrio 34 un.; 10/dia -> 4 dias vendendo; chega no dia 15; repasse 30 -> volta no dia 49
    assert payback_lote_dias(1000, 30, 10, lead_time_dias=15, prazo_repasse_dias=30) == 49
    # pagando o fornecedor em 30 dias, o dinheiro fica fora só 19 dias
    assert payback_lote_dias(1000, 30, 10, 15, 30, prazo_pagamento_fornecedor_dias=30) == 19
    # prazo de pagamento maior que tudo: payback zero, nunca negativo
    assert payback_lote_dias(1000, 30, 10, 15, 30, prazo_pagamento_fornecedor_dias=90) == 0


def test_payback_none_sem_venda_ou_sem_lucro():
    assert payback_lote_dias(1000, 30, 0, 15, 30) is None
    assert payback_lote_dias(1000, -1, 10, 15, 30) is None


def test_fluxo_de_caixa_semanal_conta_pagamento_chegada_e_repasse():
    semanas = projetar_fluxo_caixa_semanal(
        caixa_inicial=1000,
        estoque_inicial=0,
        quantidade_lote=70,
        custo_lote_total=700,
        prazo_pagamento_fornecedor_dias=0,
        lead_time_dias=7,
        venda_semanal_esperada=35,
        receita_liquida_por_unidade=20,
        prazo_repasse_dias=7,
        semanas=4,
    )
    assert [s.semana for s in semanas] == [1, 2, 3, 4]
    # semana 1: paga o lote, nada para vender
    assert semanas[0].saidas == 700 and semanas[0].entradas == 0 and semanas[0].saldo_final == 300
    assert semanas[0].mercadoria_chegou is False and semanas[0].estoque_final == 0
    # semana 2: chega e vende 35, mas o dinheiro só entra na semana 3
    assert semanas[1].mercadoria_chegou is True and semanas[1].unidades_vendidas == 35
    assert semanas[1].entradas == 0 and semanas[1].estoque_final == 35
    # semana 3: entra o repasse da semana 2 (35 × 20)
    assert semanas[2].entradas == 700 and semanas[2].saldo_final == 1000
    # semana 4: estoque acabou na semana 3; entra o repasse dela
    assert semanas[3].unidades_vendidas == 0 and semanas[3].entradas == 700
    assert semanas[3].saldo_final == 1700


def test_fluxo_de_caixa_nao_vende_mais_que_o_estoque():
    semanas = projetar_fluxo_caixa_semanal(
        caixa_inicial=0,
        estoque_inicial=10,
        quantidade_lote=0,
        custo_lote_total=0,
        prazo_pagamento_fornecedor_dias=0,
        lead_time_dias=0,
        venda_semanal_esperada=70,
        receita_liquida_por_unidade=1,
        prazo_repasse_dias=0,
        semanas=2,
    )
    assert sum(s.unidades_vendidas for s in semanas) == pytest.approx(10)
    assert semanas[-1].saldo_final == pytest.approx(10)


def test_fluxo_de_caixa_desconta_despesas_fixas():
    semanas = projetar_fluxo_caixa_semanal(
        caixa_inicial=500,
        estoque_inicial=0,
        quantidade_lote=0,
        custo_lote_total=0,
        prazo_pagamento_fornecedor_dias=0,
        lead_time_dias=0,
        venda_semanal_esperada=0,
        receita_liquida_por_unidade=0,
        prazo_repasse_dias=0,
        semanas=2,
        despesas_fixas_semanais=100,
    )
    assert [s.saldo_final for s in semanas] == [400, 300]
    assert semanas[0].cobertura_dias is None
