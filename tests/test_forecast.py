"""
Testes de src/forecast.py — previsão de demanda (Fase 2).

Cada componente é testado com séries pequenas e de resultado conhecido
(conta conferível à mão); a recuperação de padrões em histórico sintético
longo fica em tests/test_forecast_sintetico.py.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from forecast import prever_demanda  # noqa: E402

HOJE = pd.Timestamp("2026-10-01")


def _vendas(sku: str, quantidades: list[float], fim: pd.Timestamp = HOJE, **colunas) -> pd.DataFrame:
    """Uma linha por dia, terminando no dia anterior a `fim`."""
    datas = pd.date_range(end=fim - pd.Timedelta(days=1), periods=len(quantidades), freq="D")
    df = pd.DataFrame(
        {"data": datas, "sku": sku, "canal": "Shopee", "quantidade": quantidades, "preco_unitario": 10.0}
    )
    for nome, valores in colunas.items():
        df[nome] = valores
    return df


# ---------------------------------------------------------------------------
# Demanda base
# ---------------------------------------------------------------------------


def test_demanda_constante_e_prevista_exatamente():
    r = prever_demanda(_vendas("A", [10.0] * 60), HOJE, horizonte_dias=14)
    assert r.diaria.shape == (1, 14)
    assert np.allclose(r.diaria, 10.0)
    assert r.detalhes.loc[0, "demanda_base"] == pytest.approx(10.0)
    assert r.detalhes.loc[0, "janela_base_dias"] == 28


def test_pico_isolado_e_removido_da_base():
    qtd = [10.0] * 60
    qtd[-5] = 400.0  # venda atacado num dia
    r = prever_demanda(_vendas("A", qtd), HOJE)
    assert r.detalhes.loc[0, "demanda_base"] == pytest.approx(10.0)
    assert r.detalhes.loc[0, "outliers_removidos"] == 1


def test_dia_de_venda_zero_nao_censurado_conta_como_demanda():
    qtd = [10.0, 0.0] * 30  # média real 5/dia
    r = prever_demanda(_vendas("A", qtd), HOJE)
    assert r.detalhes.loc[0, "demanda_base"] == pytest.approx(5.0)


def test_ruptura_informada_fica_fora_da_base():
    qtd = [10.0] * 50 + [0.0] * 10
    ruptura = [False] * 50 + [True] * 10
    r = prever_demanda(_vendas("A", qtd, em_ruptura=ruptura), HOJE)
    # Sem tratar como censurado, a base dos últimos 28 dias seria 18*10/28 = 6,4.
    assert r.detalhes.loc[0, "demanda_base"] == pytest.approx(10.0)
    assert r.detalhes.loc[0, "dias_ruptura_informados"] == 10


def test_ruptura_final_inferida_quando_estoque_zerado():
    qtd = [10.0] * 50
    vendas = _vendas("A", qtd, fim=HOJE - pd.Timedelta(days=10))  # 10 dias finais sem nenhuma linha
    r = prever_demanda(vendas, HOJE, estoque_atual={"A": 0})
    assert r.detalhes.loc[0, "dias_ruptura_inferidos"] == 10
    assert r.detalhes.loc[0, "demanda_base"] == pytest.approx(10.0)


def test_ruptura_final_nao_inferida_com_estoque_disponivel():
    vendas = _vendas("A", [10.0] * 50, fim=HOJE - pd.Timedelta(days=10))
    r = prever_demanda(vendas, HOJE, estoque_atual={"A": 30})
    assert r.detalhes.loc[0, "dias_ruptura_inferidos"] == 0
    assert r.detalhes.loc[0, "demanda_base"] == pytest.approx(180 / 28)  # 18 dias × 10 em 28


def test_ruptura_final_nao_inferida_quando_zeros_sao_plausiveis_para_o_giro():
    # Giro de 0,1/dia: 3 dias sem venda têm probabilidade exp(-0,3) ≈ 74% — normal.
    qtd = ([1.0] + [0.0] * 9) * 6
    vendas = _vendas("A", qtd, fim=HOJE - pd.Timedelta(days=3))
    r = prever_demanda(vendas, HOJE, estoque_atual={"A": 0})
    assert r.detalhes.loc[0, "dias_ruptura_inferidos"] == 0


def test_ruptura_nao_inferida_sem_estoque_informado():
    vendas = _vendas("A", [10.0] * 50, fim=HOJE - pd.Timedelta(days=10))
    r = prever_demanda(vendas, HOJE)
    assert r.detalhes.loc[0, "dias_ruptura_inferidos"] == 0


def test_dias_antes_da_primeira_venda_nao_contam_como_zero():
    r = prever_demanda(_vendas("A", [8.0] * 20), HOJE)  # produto lançado há 20 dias
    assert r.detalhes.loc[0, "demanda_base"] == pytest.approx(8.0)
    assert r.detalhes.loc[0, "dias_historico"] == 20


def test_janela_maior_quando_a_recente_tem_poucos_dias_validos():
    qtd = [6.0] * 90
    ruptura = [False] * 70 + [True] * 20  # só 8 dias válidos nos últimos 28
    r = prever_demanda(_vendas("A", qtd, em_ruptura=ruptura), HOJE)
    assert r.detalhes.loc[0, "janela_base_dias"] == 56


def test_sku_sem_historico_previsto_zero():
    r = prever_demanda(_vendas("A", [5.0] * 30), HOJE, skus=["A", "NOVO"])
    assert r.detalhes.set_index("sku").loc["NOVO", "metodo"] == "sem_historico"
    assert np.allclose(r.diaria[1], 0.0)


def test_sku_todo_censurado_previsto_zero_sem_erro():
    r = prever_demanda(_vendas("A", [0.0] * 30, em_ruptura=[True] * 30), HOJE)
    assert r.detalhes.loc[0, "metodo"] == "sem_historico"
    assert np.allclose(r.diaria, 0.0)


def test_vendas_vazias():
    vazio = _vendas("A", [1.0]).iloc[0:0]
    r = prever_demanda(vazio, HOJE, skus=["A"], horizonte_dias=5)
    assert r.diaria.shape == (1, 5)
    assert np.allclose(r.diaria, 0.0)


def test_lista_de_skus_vazia():
    r = prever_demanda(_vendas("A", [1.0] * 5), HOJE, skus=[])
    assert r.diaria.shape == (0, 90)
    assert r.soma(10).shape == (0,)


# ---------------------------------------------------------------------------
# Vazamento temporal e soma do horizonte
# ---------------------------------------------------------------------------


def test_previsao_ignora_dados_futuros():
    passado = _vendas("A", [10.0] * 60)
    futuro = _vendas("A", [999.0] * 30, fim=HOJE + pd.Timedelta(days=30))  # de HOJE em diante
    r1 = prever_demanda(passado, HOJE)
    r2 = prever_demanda(pd.concat([passado, futuro], ignore_index=True), HOJE)
    assert np.array_equal(r1.diaria, r2.diaria)
    pd.testing.assert_frame_equal(r1.detalhes, r2.detalhes)


def test_soma_inteira_fracionaria_e_alem_do_horizonte():
    r = prever_demanda(_vendas("A", [10.0] * 60), HOJE, horizonte_dias=10)
    assert r.soma(7)[0] == pytest.approx(70.0)
    assert r.soma(7.5)[0] == pytest.approx(75.0)
    assert r.soma(15)[0] == pytest.approx(150.0)  # 5 dias além do horizonte = média da cauda
    assert r.soma(0)[0] == 0.0


def test_soma_com_um_horizonte_por_sku():
    vendas = pd.concat([_vendas("A", [10.0] * 60), _vendas("B", [2.0] * 60)])
    r = prever_demanda(vendas, HOJE, horizonte_dias=30)
    assert np.allclose(r.soma(np.array([3, 10])), [30.0, 20.0])


# ---------------------------------------------------------------------------
# Tendência
# ---------------------------------------------------------------------------


def test_tendencia_de_crescimento_linear_acompanha_o_nivel_atual():
    qtd = [10.0 + 0.2 * t for t in range(120)]  # amanhã "de verdade" seria 34
    r = prever_demanda(_vendas("A", qtd), HOJE, horizonte_dias=7)
    d = r.detalhes.loc[0]
    assert bool(d["tendencia_aplicada"])
    assert d["tendencia_razao_28d"] == pytest.approx(31.1 / 25.5, rel=1e-3)
    assert r.diaria[0, 0] == pytest.approx(34.0, rel=0.05)
    # Sem tendência, a previsão ficaria presa na média recente (31,1).
    assert r.diaria[0, 0] > 33.0


def test_tendencia_de_queda():
    qtd = [40.0 - 0.2 * t for t in range(120)]
    r = prever_demanda(_vendas("A", qtd), HOJE, horizonte_dias=7)
    assert r.detalhes.loc[0, "tendencia_razao_28d"] < 1
    assert r.diaria[0, 0] < r.detalhes.loc[0, "demanda_base"]


def test_tendencia_explosiva_fica_limitada_ao_teto():
    qtd = [1.0] * 28 + [20.0] * 28  # razão 20×
    r = prever_demanda(_vendas("A", qtd), HOJE, horizonte_dias=120)
    base = r.detalhes.loc[0, "demanda_base"]
    assert r.diaria.max() <= base * 1.30 + 1e-9
    assert r.diaria.min() >= base * 0.70 - 1e-9


def test_tendencia_amortecida_nao_cresce_para_sempre():
    qtd = [10.0 + 0.05 * t for t in range(120)]
    r = prever_demanda(_vendas("A", qtd), HOJE, horizonte_dias=365)
    fator = r.diaria[0] / r.detalhes.loc[0, "demanda_base"]
    assert fator[-1] - fator[300] < 1e-3  # já convergiu (0,98^300 ≈ 0,2%)


def test_tendencia_nao_aplicada_com_historico_curto():
    r = prever_demanda(_vendas("A", [5.0] * 40), HOJE)
    assert not bool(r.detalhes.loc[0, "tendencia_aplicada"])
    assert np.allclose(r.diaria, 5.0)


def test_tendencia_nao_aplicada_com_volume_muito_baixo():
    qtd = ([0.0] * 6 + [1.0]) * 4 + ([0.0] * 13 + [1.0]) * 2  # 6 unidades em 56 dias
    r = prever_demanda(_vendas("A", qtd), HOJE)
    assert not bool(r.detalhes.loc[0, "tendencia_aplicada"])


def test_pico_isolado_nao_vira_tendencia():
    qtd = [10.0] * 56
    qtd[-3] = 500.0
    r = prever_demanda(_vendas("A", qtd), HOJE)
    assert r.detalhes.loc[0, "tendencia_razao_28d"] == pytest.approx(1.0)
