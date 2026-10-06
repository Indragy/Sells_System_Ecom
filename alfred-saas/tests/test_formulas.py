from __future__ import annotations

from decimal import Decimal

import pytest

from alfred.engine.formulas import (
    calcular_estoque_seguranca_estatistico,
    calcular_estoque_seguranca_fallback_pico_demanda,
    calcular_lote_economico_compra,
    calcular_ponto_pedido,
    calcular_quantidade_sugerida,
    escolher_metodo_estoque_seguranca,
)


def test_escolhe_metodo_estatistico_com_historico_suficiente():
    assert escolher_metodo_estoque_seguranca(30) == "estatistico"
    assert escolher_metodo_estoque_seguranca(365) == "estatistico"


def test_escolhe_fallback_pico_demanda_com_pouco_historico():
    assert escolher_metodo_estoque_seguranca(29) == "fallback_pico_demanda"
    assert escolher_metodo_estoque_seguranca(0) == "fallback_pico_demanda"


def test_estoque_seguranca_estatistico_varia_pelo_nivel_de_servico_da_classe():
    kwargs = {"desvio_padrao_demanda_diaria": Decimal(10), "lead_time_dias": Decimal(9)}
    seg_a = calcular_estoque_seguranca_estatistico(**kwargs, classe_abc="A")
    seg_b = calcular_estoque_seguranca_estatistico(**kwargs, classe_abc="B")
    seg_c = calcular_estoque_seguranca_estatistico(**kwargs, classe_abc="C")
    assert seg_a > seg_b > seg_c


def test_estoque_seguranca_estatistico_nunca_negativo():
    seg = calcular_estoque_seguranca_estatistico(Decimal(0), Decimal(5), "A")
    assert seg == 0


def test_estoque_seguranca_fallback_reproduz_a_formula_da_planilha():
    # Mesmo exemplo da aba Compras (linha do "Jogo de Panelas"): pico de
    # venda/dia entre T1..T4 x lead time máximo, menos VMD planejamento x
    # lead time normal.
    seg = calcular_estoque_seguranca_fallback_pico_demanda(
        pico_demanda_diaria=Decimal("3.75"),
        lead_time_maximo_dias=Decimal(50),
        demanda_diaria_planejada=Decimal("3.1"),
        lead_time_dias=Decimal(35),
    )
    assert seg == 79  # ceil(3.75*50 - 3.1*35) = ceil(187.5 - 108.5) = 79


def test_estoque_seguranca_fallback_nunca_negativo_quando_lead_time_normal_domina():
    seg = calcular_estoque_seguranca_fallback_pico_demanda(
        pico_demanda_diaria=Decimal(1),
        lead_time_maximo_dias=Decimal(5),
        demanda_diaria_planejada=Decimal(10),
        lead_time_dias=Decimal(10),
    )
    assert seg == 0


def test_ponto_pedido_soma_consumo_no_lead_time_e_estoque_de_seguranca():
    pp = calcular_ponto_pedido(
        demanda_diaria_planejada=Decimal(5),
        lead_time_dias=Decimal(10),
        estoque_seguranca=Decimal(20),
    )
    assert pp == 70


def test_quantidade_sugerida_zero_quando_estoque_acima_do_ponto_de_pedido():
    qtd = calcular_quantidade_sugerida(
        demanda_diaria_planejada=Decimal(5),
        lead_time_dias=Decimal(10),
        ciclo_revisao_dias=Decimal(30),
        estoque_seguranca=Decimal(20),
        estoque_disponivel=Decimal(1000),
        multiplo_embalagem=1,
        pedido_minimo_fornecedor_unidades=1,
    )
    assert qtd == 0


def test_quantidade_sugerida_respeita_multiplo_de_embalagem():
    qtd = calcular_quantidade_sugerida(
        demanda_diaria_planejada=Decimal(5),
        lead_time_dias=Decimal(10),
        ciclo_revisao_dias=Decimal(30),
        estoque_seguranca=Decimal(0),
        estoque_disponivel=Decimal(0),
        multiplo_embalagem=12,
        pedido_minimo_fornecedor_unidades=1,
    )
    # estoque alvo = 5*(10+30)+0 = 200; necessidade = 200; ceil(200/12)*12 = 204
    assert qtd == 204
    assert qtd % 12 == 0


def test_quantidade_sugerida_respeita_pedido_minimo_do_fornecedor_mesmo_quando_multiplo_e_menor():
    # Esta é exatamente a lacuna encontrada na planilha: ela só aplicava
    # o múltiplo de embalagem. Aqui a necessidade bruta (20) arredondada
    # ao múltiplo (5) daria 20, mas o MOQ do fornecedor (500) prevalece.
    qtd = calcular_quantidade_sugerida(
        demanda_diaria_planejada=Decimal(2),
        lead_time_dias=Decimal(5),
        ciclo_revisao_dias=Decimal(5),
        estoque_seguranca=Decimal(0),
        estoque_disponivel=Decimal(0),
        multiplo_embalagem=5,
        pedido_minimo_fornecedor_unidades=500,
    )
    assert qtd == 500


@pytest.mark.parametrize("estoque_disponivel", [Decimal(0), Decimal(49)])
def test_quantidade_sugerida_positiva_quando_estoque_no_ponto_de_pedido_ou_abaixo(
    estoque_disponivel,
):
    qtd = calcular_quantidade_sugerida(
        demanda_diaria_planejada=Decimal(5),
        lead_time_dias=Decimal(10),
        ciclo_revisao_dias=Decimal(30),
        estoque_seguranca=Decimal(0),
        estoque_disponivel=estoque_disponivel,
        multiplo_embalagem=1,
        pedido_minimo_fornecedor_unidades=1,
    )
    assert qtd > 0


def test_lote_economico_compra_cresce_com_a_demanda():
    kwargs = dict(
        custo_fazer_pedido_reais=Decimal(80),
        custo_unitario_reais=Decimal(50),
        custo_anual_armazenagem_percentual=Decimal("0.25"),
    )
    eoq_baixa_demanda = calcular_lote_economico_compra(
        demanda_anual_unidades=Decimal(100), **kwargs
    )
    eoq_alta_demanda = calcular_lote_economico_compra(
        demanda_anual_unidades=Decimal(10000), **kwargs
    )
    assert eoq_alta_demanda > eoq_baixa_demanda


def test_lote_economico_compra_zero_sem_demanda():
    assert (
        calcular_lote_economico_compra(
            demanda_anual_unidades=Decimal(0),
            custo_fazer_pedido_reais=Decimal(80),
            custo_unitario_reais=Decimal(50),
            custo_anual_armazenagem_percentual=Decimal("0.25"),
        )
        == 0
    )
