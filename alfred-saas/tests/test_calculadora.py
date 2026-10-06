from __future__ import annotations

from decimal import Decimal

from alfred.engine.calculadora import CalculadoraEntrada, calcular


def _entrada_base(**overrides: object) -> CalculadoraEntrada:
    base = dict(
        demanda_diaria_planejada=Decimal("5"),
        dias_de_historico_de_venda=120,
        desvio_padrao_demanda_diaria=Decimal("2"),
        classe_abc="A",
        lead_time_dias=Decimal("10"),
        lead_time_maximo_dias=Decimal("15"),
        ciclo_revisao_dias=Decimal("30"),
        estoque_disponivel=Decimal("0"),
        multiplo_embalagem=1,
        pedido_minimo_fornecedor_unidades=1,
        custo_unitario_reais=Decimal("20"),
    )
    base.update(overrides)
    return CalculadoraEntrada(**base)


def test_usa_metodo_estatistico_com_historico_suficiente_e_nao_gera_aviso():
    resultado = calcular(_entrada_base(dias_de_historico_de_venda=120))
    assert resultado.metodo_estoque_seguranca_usado == "estatistico"
    assert resultado.avisos == []


def test_usa_fallback_e_avisa_quando_historico_e_curto():
    resultado = calcular(
        _entrada_base(dias_de_historico_de_venda=10, pico_demanda_diaria=Decimal("8"))
    )
    assert resultado.metodo_estoque_seguranca_usado == "fallback_pico_demanda"
    assert len(resultado.avisos) == 1
    assert "10 dia(s)" in resultado.avisos[0]


def test_custo_compra_e_quantidade_vezes_custo_unitario():
    resultado = calcular(_entrada_base(custo_unitario_reais=Decimal("20")))
    assert resultado.custo_compra_reais == Decimal(resultado.quantidade_sugerida) * Decimal("20")


def test_sem_canal_nem_preco_nao_calcula_taxa():
    resultado = calcular(_entrada_base())
    assert resultado.comissao_canal_percentual is None
    assert resultado.valor_liquido_por_unidade_reais is None


def test_com_canal_e_preco_calcula_taxa_e_valor_liquido():
    resultado = calcular(
        _entrada_base(canal="Mercado Livre Clássico", preco_venda_reais=Decimal("50"))
    )
    assert resultado.comissao_canal_percentual == Decimal("0.13")
    assert resultado.valor_liquido_por_unidade_reais == Decimal("37.5")


def test_sem_dados_financeiros_nao_calcula_saldo_real():
    resultado = calcular(_entrada_base())
    assert resultado.saldo_real_apos_compras_reais is None


def test_com_dados_financeiros_calcula_saldo_real():
    resultado = calcular(
        _entrada_base(
            saldo_projetado_apos_compras_reais=Decimal("10000"),
            despesas_fixas_mensais_reais=Decimal("9500"),
        )
    )
    assert resultado.saldo_real_apos_compras_reais == Decimal("500")
