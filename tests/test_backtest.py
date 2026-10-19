"""
Testes para src/backtest.py.

O cenário de ruptura evitada é verificado à mão (números pequenos e
redondos, ver comentários passo a passo) para garantir que a reconstrução
retroativa e a simulação "com Alfred" fazem exatamente a conta que a
docstring do módulo descreve — não só "roda sem erro".
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from backtest import (  # noqa: E402
    PREMISSAS_BACKTEST,
    _capital_excesso_evitavel_reais,
    executar_backtest,
)


def _vendas_constantes(sku: str, inicio: str, n_dias: int, quantidade: float, preco_unitario: float) -> pd.DataFrame:
    datas = pd.date_range(inicio, periods=n_dias, freq="D")
    return pd.DataFrame(
        {
            "data": datas,
            "sku": sku,
            "canal": "Mercado Livre",
            "quantidade": quantidade,
            "preco_unitario": preco_unitario,
        }
    )


def _estoque_df(linhas: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(linhas)


def _fornecedores_df(linhas: list[dict]) -> pd.DataFrame:
    return pd.DataFrame(linhas)


# ---------------------------------------------------------------------------
# Cenário hand-verificado: ruptura evitada
#
# 40 dias de venda constante (10 unid./dia) antes de "hoje" -> velocidade de
# referência = 10,0 exatamente (as 3 janelas de 7/14/30 dias batem com os
# dados). Estoque atual = 0 -> reconstrução retroativa mostra exatamente 1
# dia de ruptura (o último dia da janela de backtest de 5 dias, que é
# justamente "estoque_atual" = 0). lead_time = 2 dias, MOQ = 1.
#
# Reconstrução retroativa (estoque(dia) = 0 + soma(vendas futuras no período)):
#   10-10 (último dia): 0            -> RUPTURA
#   10-09:              10
#   10-08:              20
#   10-07:              30
#   10-06 (1º dia):     40
#
# Simulação "com Alfred" (ponto_pedido = 10*2+0 = 20):
#   10-06: 40 -10 = 30            (30 > ponto_pedido, sem pedido)
#   10-07: 30 -10 = 20            (20 <= ponto_pedido -> pedido de 280un, chega 10-09)
#   10-08: 20 -10 = 10            (pedido já pendente, não dispara outro)
#   10-09: chega o pedido (+280) = 290, depois -10 = 280
#   10-10: 280 -10 = 270          (nunca chega a <= 0)
#
# -> 0 dias de ruptura simulados, 1 dia evitado.
# -> R$ evitado = 1 dia * velocidade média (10,0) * margem (preço 50 - custo 30 = 20) = 200,0
# ---------------------------------------------------------------------------
def test_backtest_ruptura_evitada_bate_com_a_conta_manual():
    hoje = pd.Timestamp("2026-10-11")
    vendas = _vendas_constantes("SKU_X", "2026-09-01", n_dias=40, quantidade=10.0, preco_unitario=50.0)
    estoque = _estoque_df(
        [{"sku": "SKU_X", "produto": "Produto X", "estoque_atual": 0, "estoque_minimo": 0, "deposito": "Central"}]
    )
    fornecedores = _fornecedores_df(
        [
            {
                "sku": "SKU_X",
                "fornecedor": "Fornecedor Único",
                "lead_time_dias": 2,
                "lead_time_maximo_dias": 2,
                "quantidade_minima_pedido": 1,
                "custo_unitario": 30.0,
                "ativo": True,
            }
        ]
    )

    resultado = executar_backtest(vendas, estoque, fornecedores, hoje=hoje, janela_dias=5)

    linha = resultado.por_sku.iloc[0]
    assert linha["dias_ruptura_real"] == 1
    assert linha["dias_ruptura_simulado"] == 0
    assert linha["dias_ruptura_evitados"] == 1
    assert linha["r_evitado_ruptura_reais"] == pytest.approx(200.0)

    assert resultado.dias_ruptura_evitados_total == 1
    assert resultado.r_evitado_ruptura_reais == pytest.approx(200.0)
    assert resultado.janela_dias == 5
    assert resultado.premissas == PREMISSAS_BACKTEST


def test_backtest_sem_nenhuma_ruptura_real_nao_mostra_r_evitado():
    # estoque atual bem acima da demanda -> nunca ruptura, mesmo sem Alfred.
    hoje = pd.Timestamp("2026-10-11")
    vendas = _vendas_constantes("SKU_Y", "2026-09-01", n_dias=40, quantidade=2.0, preco_unitario=50.0)
    estoque = _estoque_df(
        [{"sku": "SKU_Y", "produto": "Produto Y", "estoque_atual": 500, "estoque_minimo": 0, "deposito": "Central"}]
    )
    fornecedores = _fornecedores_df(
        [
            {
                "sku": "SKU_Y", "fornecedor": "F1", "lead_time_dias": 5, "lead_time_maximo_dias": 5,
                "quantidade_minima_pedido": 1, "custo_unitario": 10.0, "ativo": True,
            }
        ]
    )

    resultado = executar_backtest(vendas, estoque, fornecedores, hoje=hoje, janela_dias=10)

    linha = resultado.por_sku.iloc[0]
    assert linha["dias_ruptura_real"] == 0
    assert linha["dias_ruptura_evitados"] == 0
    assert linha["r_evitado_ruptura_reais"] == 0.0


# ---------------------------------------------------------------------------
# Capital em excesso evitável (conta estática, não simulada — ver docstring
# do módulo para o porquê)
# ---------------------------------------------------------------------------
def test_capital_excesso_evitavel_so_se_aplica_a_skus_em_excesso():
    valor = _capital_excesso_evitavel_reais(
        urgencia="OK", estoque_atual=1000.0, velocidade_referencia=5.0, estoque_minimo=20.0, custo_unitario=10.0
    )
    assert valor == 0.0


def test_capital_excesso_evitavel_e_a_diferenca_para_o_nivel_saudavel():
    # nível saudável = 5*30 (horizonte padrão) + 20 = 170; excesso = (1000-170)*10 = 8300
    valor = _capital_excesso_evitavel_reais(
        urgencia="Excesso", estoque_atual=1000.0, velocidade_referencia=5.0, estoque_minimo=20.0, custo_unitario=10.0
    )
    assert valor == pytest.approx(8300.0)


def test_capital_excesso_evitavel_nunca_fica_negativo():
    # estoque atual já abaixo do nível saudável -> 0, não negativo.
    valor = _capital_excesso_evitavel_reais(
        urgencia="Excesso", estoque_atual=50.0, velocidade_referencia=5.0, estoque_minimo=20.0, custo_unitario=10.0
    )
    assert valor == 0.0


def test_backtest_sku_em_excesso_aparece_com_capital_evitavel_no_resultado():
    # sem nenhuma venda recente e com muito estoque -> classificado "Excesso"
    # (ver analysis.classificar_urgencia).
    hoje = pd.Timestamp("2026-10-11")
    vendas = pd.DataFrame(columns=["data", "sku", "canal", "quantidade", "preco_unitario"]).astype(
        {"data": "datetime64[ns]", "quantidade": "int64", "preco_unitario": "float64"}
    )
    estoque = _estoque_df(
        [{"sku": "SKU_PARADO", "produto": "Parado", "estoque_atual": 300, "estoque_minimo": 0, "deposito": "Central"}]
    )
    fornecedores = _fornecedores_df(
        [
            {
                "sku": "SKU_PARADO", "fornecedor": "F1", "lead_time_dias": 10, "lead_time_maximo_dias": 10,
                "quantidade_minima_pedido": 1, "custo_unitario": 7.0, "ativo": True,
            }
        ]
    )

    resultado = executar_backtest(vendas, estoque, fornecedores, hoje=hoje, janela_dias=30)

    linha = resultado.por_sku.iloc[0]
    assert linha["urgencia"] == "Excesso"
    # nível saudável = 0*30 + 0 = 0 (sem venda nenhuma) -> todo o estoque é excesso
    assert linha["r_evitado_excesso_reais"] == pytest.approx(300 * 7.0)
    assert resultado.r_evitado_excesso_reais == pytest.approx(300 * 7.0)


def test_backtest_sem_nenhum_sku_devolve_totais_zerados():
    hoje = pd.Timestamp("2026-10-11")
    vendas = pd.DataFrame(columns=["data", "sku", "canal", "quantidade", "preco_unitario"]).astype(
        {"data": "datetime64[ns]", "quantidade": "int64", "preco_unitario": "float64"}
    )
    estoque = _estoque_df([]).reindex(columns=["sku", "produto", "estoque_atual", "estoque_minimo", "deposito"])
    fornecedores = _fornecedores_df([]).reindex(
        columns=["sku", "fornecedor", "lead_time_dias", "lead_time_maximo_dias", "quantidade_minima_pedido", "custo_unitario", "ativo"]
    )

    resultado = executar_backtest(vendas, estoque, fornecedores, hoje=hoje)

    assert resultado.por_sku.empty
    assert resultado.r_evitado_ruptura_reais == 0.0
    assert resultado.r_evitado_excesso_reais == 0.0
    assert resultado.dias_ruptura_evitados_total == 0
