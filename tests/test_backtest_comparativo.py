"""
Backtest comparativo (Fase 2): baseline (média móvel) × previsão, em janela
deslizante, sobre a mesma política de reposição e a mesma demanda real.

Inclui o teste de AUSÊNCIA DE VAZAMENTO TEMPORAL: os parâmetros calculados
em cada origem não podem mudar quando os dados posteriores a ela mudam, e
nenhuma chamada da análise pode receber uma venda de data >= origem.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import backtest  # noqa: E402
from backtest import (  # noqa: E402
    _parametros_na_origem,
    _promocoes_do_historico,
    _simular_politica,
    comparar_metodos,
)
from calendario_comercial import interpretar_calendario  # noqa: E402
from dados_sinteticos import BLACK_FRIDAY, gerar_historico_sintetico  # noqa: E402

CALENDARIO_BF = interpretar_calendario({"datas": [BLACK_FRIDAY]})


@pytest.fixture(scope="module")
def sazonal():
    """Avaliação em novembro-dezembro (Black Friday + pico de fim de ano)."""
    return gerar_historico_sintetico(n_skus_por_categoria=6, hoje=pd.Timestamp("2026-12-31"), seed=7)


@pytest.fixture(scope="module")
def comparacao_sazonal(sazonal):
    return comparar_metodos(
        sazonal.vendas, sazonal.estoque, sazonal.fornecedores, sazonal.hoje,
        demanda=sazonal.demanda, calendario=CALENDARIO_BF,
    )


# ---------------------------------------------------------------------------
# Vazamento temporal
# ---------------------------------------------------------------------------


def test_nenhuma_analise_recebe_venda_de_data_igual_ou_posterior_a_origem(sazonal, monkeypatch):
    chamadas = []
    original = backtest.analisar_skus

    def espiao(vendas, estoque, fornecedores, hoje=None, **kwargs):
        chamadas.append((vendas["data"].max(), hoje))
        assert vendas.empty or vendas["data"].max() < hoje, "vazamento: venda do futuro chegou na análise"
        return original(vendas, estoque, fornecedores, hoje=hoje, **kwargs)

    monkeypatch.setattr(backtest, "analisar_skus", espiao)
    comparar_metodos(sazonal.vendas, sazonal.estoque, sazonal.fornecedores, sazonal.hoje,
                     n_origens=3, demanda=sazonal.demanda, calendario=CALENDARIO_BF)
    assert len(chamadas) == 6  # 3 origens × 2 métodos


def test_parametros_de_cada_origem_nao_mudam_quando_o_futuro_muda(sazonal):
    origem = sazonal.hoje - pd.Timedelta(days=21)
    futuro_alterado = sazonal.vendas.copy()
    depois = futuro_alterado["data"] >= origem
    futuro_alterado.loc[depois, "quantidade"] = futuro_alterado.loc[depois, "quantidade"] * 7 + 3
    futuro_alterado.loc[depois, "em_ruptura"] = True
    for metodo in ("media_movel", "previsao"):
        p1, d1 = _parametros_na_origem(sazonal.vendas, sazonal.estoque, sazonal.fornecedores, origem, metodo,
                                       calendario=CALENDARIO_BF)
        p2, d2 = _parametros_na_origem(futuro_alterado, sazonal.estoque, sazonal.fornecedores, origem, metodo,
                                       calendario=CALENDARIO_BF)
        pd.testing.assert_frame_equal(p1, p2)
        assert np.array_equal(d1, d2)


def test_backtest_inteiro_so_muda_nas_origens_posteriores_a_alteracao(sazonal):
    r1 = comparar_metodos(sazonal.vendas, sazonal.estoque, sazonal.fornecedores, sazonal.hoje,
                          n_origens=4, demanda=sazonal.demanda, calendario=CALENDARIO_BF)
    corte = r1.origens[2]
    alterado = sazonal.vendas.copy()
    alterado.loc[alterado["data"] >= corte, "quantidade"] *= 5
    r2 = comparar_metodos(alterado, sazonal.estoque, sazonal.fornecedores, sazonal.hoje,
                          n_origens=4, demanda=sazonal.demanda, calendario=CALENDARIO_BF)
    antes = lambda r: r.parametros_por_origem[r.parametros_por_origem["origem"] <= corte].reset_index(drop=True)  # noqa: E731
    depois = lambda r: r.parametros_por_origem[r.parametros_por_origem["origem"] > corte].reset_index(drop=True)  # noqa: E731
    pd.testing.assert_frame_equal(antes(r1), antes(r2))
    assert not depois(r1).equals(depois(r2))


# ---------------------------------------------------------------------------
# Resultado em dados sintéticos sazonais
# ---------------------------------------------------------------------------


def test_previsao_aprovada_no_periodo_sazonal(comparacao_sazonal):
    t = comparacao_sazonal.total
    assert comparacao_sazonal.aprovado
    assert t["wape_previsao"] < t["wape_baseline"] * 0.7
    assert t["dias_ruptura_previsao"] < t["dias_ruptura_baseline"]
    assert t["venda_perdida_evitada_reais"] > 0
    assert t["ganho_total_reais"] > 0


def test_janela_e_origens(comparacao_sazonal, sazonal):
    r = comparacao_sazonal
    assert len(r.origens) == 8
    assert r.origens[0] == sazonal.hoje - pd.Timedelta(days=56)
    assert r.inicio == r.origens[0] and r.fim == sazonal.hoje
    assert all((b - a).days == 7 for a, b in zip(r.origens, r.origens[1:]))
    assert set(r.parametros_por_origem["metodo"]) == {"baseline", "previsao"}


def test_total_e_categorias_somam_os_skus(comparacao_sazonal):
    r = comparacao_sazonal
    for coluna in ("dias_ruptura_baseline", "venda_perdida_reais_previsao", "ganho_total_reais", "demanda_real"):
        assert r.total[coluna] == pytest.approx(r.por_sku[coluna].sum())
        assert r.por_categoria[coluna].sum() == pytest.approx(r.por_sku[coluna].sum())
    # WAPE do total recalculado das somas, não média dos WAPEs por SKU.
    assert r.total["wape_previsao"] == pytest.approx(r.por_sku["erro_abs_previsao"].sum() / r.por_sku["demanda_real"].sum())
    assert r.total["n_skus_piorou"] == int(r.por_sku["piorou"].sum())


def test_casos_em_que_a_previsao_piorou_sao_identificados(comparacao_sazonal):
    r = comparacao_sazonal
    piorou = r.por_sku[r.por_sku["piorou"]]
    assert (piorou["ganho_total_reais"] < 0).all()
    assert (r.por_sku.loc[~r.por_sku["piorou"], "ganho_total_reais"] >= -0.005).all()


def test_premissas_explicitas(comparacao_sazonal):
    texto = " ".join(comparacao_sazonal.premissas)
    assert "SOMENTE vendas anteriores à origem" in texto
    assert "custo total" in texto and "APROVADA" in texto
    assert "Demanda real informada" in texto


def test_demanda_constante_empata_e_nao_aprova():
    datas = pd.date_range("2026-04-01", "2026-09-30", freq="D")
    vendas = pd.DataFrame({"data": datas, "sku": "A", "canal": "Shopee", "quantidade": 10.0, "preco_unitario": 50.0})
    estoque = pd.DataFrame({"sku": ["A"], "produto": ["A"], "estoque_atual": [100], "estoque_minimo": pd.array([5], dtype="Int64"),
                            "deposito": "C"})
    fornecedores = pd.DataFrame({"sku": ["A"], "fornecedor": "F", "lead_time_dias": 7, "lead_time_maximo_dias": 7,
                                 "quantidade_minima_pedido": 1, "custo_unitario": 20.0, "ativo": True})
    r = comparar_metodos(vendas, estoque, fornecedores, pd.Timestamp("2026-10-01"), calendario=[])
    assert r.total["ganho_total_reais"] == pytest.approx(0.0, abs=1e-6)
    assert not r.aprovado  # empatar não é superar o baseline
    assert r.total["wape_baseline"] == pytest.approx(0.0) and r.total["wape_previsao"] == pytest.approx(0.0)


def test_sem_demanda_informada_usa_vendas_e_tira_rupturas_do_erro():
    datas = pd.date_range("2026-04-01", "2026-09-30", freq="D")
    vendas = pd.DataFrame({"data": datas, "sku": "A", "canal": "Shopee", "quantidade": 10.0, "preco_unitario": 50.0,
                           "em_ruptura": pd.array([False] * len(datas), dtype="boolean")})
    ultimos = vendas["data"] >= "2026-09-20"
    vendas.loc[ultimos, "quantidade"] = 0.0
    vendas.loc[ultimos, "em_ruptura"] = True
    estoque = pd.DataFrame({"sku": ["A"], "produto": ["A"], "estoque_atual": [0], "estoque_minimo": pd.array([0], dtype="Int64"),
                            "deposito": "C"})
    fornecedores = pd.DataFrame({"sku": ["A"], "fornecedor": "F", "lead_time_dias": 7, "lead_time_maximo_dias": 7,
                                 "quantidade_minima_pedido": 1, "custo_unitario": 20.0, "ativo": True})
    r = comparar_metodos(vendas, estoque, fornecedores, pd.Timestamp("2026-10-01"), calendario=[])
    # Só os dias sem ruptura entram no erro: previsão 10/dia × real 10/dia.
    assert r.total["wape_previsao"] == pytest.approx(0.0)
    assert "Demanda real aproximada pelas vendas" in " ".join(r.premissas)


# ---------------------------------------------------------------------------
# Peças internas
# ---------------------------------------------------------------------------


def test_promocoes_do_historico_viram_blocos_por_sku():
    vendas = pd.DataFrame({
        "data": pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-10", "2026-01-02"]),
        "sku": ["A", "A", "A", "A", "B"],
        "em_promocao": pd.array([True, True, False, True, True], dtype="boolean"),
    })
    blocos = _promocoes_do_historico(vendas)
    assert list(zip(blocos["sku"], blocos["data_inicio"].dt.day, blocos["data_fim"].dt.day)) == [
        ("A", 1, 2), ("A", 10, 10), ("B", 2, 2)
    ]
    assert _promocoes_do_historico(vendas.drop(columns="em_promocao")) is None


def test_simulacao_conferida_a_mao():
    """1 SKU, demanda 10/dia, lead time 2, ponto de pedido 25, demanda de
    reposição 30, sem estoque de segurança, MOQ 1, estoque inicial 30.
    dia 0: 30-10=20 -> posição 20 <= 25 -> pede 30+0-20 = 10 (chega no dia 2)
    dia 1: 20-10=10 -> posição 10+10=20 <= 25 -> pede 10 (chega no dia 3)
    dia 2: +10 -> 20-10=10 -> posição 10+10=20 -> pede 10 ... regime: nunca rompe."""
    p = pd.DataFrame({"ponto_pedido": [25.0], "estoque_seguranca": [0.0], "demanda_reposicao": [30.0],
                      "lead_time_dias": [2], "quantidade_minima_pedido": [1.0]})
    real = np.full((1, 10), 10.0)
    sim = _simular_politica(real, [p], np.array([30.0]), passo=7)
    assert sim["dias_ruptura"][0] == 0
    assert list(sim["estoque_fim_dia"][0, :4]) == [20.0, 10.0, 10.0, 10.0]
    # Sem pedido nenhum (ponto de pedido negativo): rompe no dia 3 em diante.
    p_sem = p.assign(ponto_pedido=-1.0)
    sem = _simular_politica(real, [p_sem], np.array([30.0]), passo=7)
    assert sem["dias_ruptura"][0] == 7
    assert sem["unidades_perdidas"][0] == 70.0
