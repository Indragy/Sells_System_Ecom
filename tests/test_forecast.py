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


@pytest.fixture(autouse=True)
def _sem_calendario_comercial(tmp_path, monkeypatch):
    """Os testes de cada componente rodam SEM datas comerciais (senão o 9.9
    e o Dia das Crianças, que caem nos históricos de teste, entram na
    conta). O calendário é testado à parte, passando `calendario=` explícito."""
    vazio = tmp_path / "calendario_vazio.json"
    vazio.write_text('{"datas": []}', encoding="utf-8")
    monkeypatch.setenv("ALFRED_CALENDARIO_COMERCIAL", str(vazio))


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
    # Aproximado: o fator de dia da semana ajustado a 8 semanas de um padrão
    # de período 2 tem ruído; o que importa é não virar 10 (zeros descartados).
    assert r.detalhes.loc[0, "demanda_base"] == pytest.approx(5.0, rel=0.1)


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
    # 18 dias × 10 em 28 (aproximado: ver comentário do teste de zeros acima).
    assert r.detalhes.loc[0, "demanda_base"] == pytest.approx(180 / 28, rel=0.1)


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
    d = r.detalhes.loc[0]
    assert d["tendencia_razao_28d"] == pytest.approx(20.0, rel=0.01)
    assert d["fator_tendencia_inicio"] <= 1.30 + 1e-9
    assert d["fator_tendencia_fim"] == pytest.approx(1.30)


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


# ---------------------------------------------------------------------------
# Sazonalidade semanal e anual (com herança SKU -> categoria -> loja)
# ---------------------------------------------------------------------------

FATORES_SEMANA = np.array([0.8, 0.9, 1.0, 1.0, 1.1, 1.5, 0.7])  # seg..dom, média 1


def _serie(sku: str, n_dias: int, nivel: float, fim: pd.Timestamp = HOJE, mes_fator=None, semana=True,
           crescimento_anual: float = 0.0, ruido_seed: int | None = None) -> pd.DataFrame:
    datas = pd.date_range(end=fim - pd.Timedelta(days=1), periods=n_dias, freq="D")
    valores = np.full(n_dias, nivel, dtype=float)
    if semana:
        valores = valores * FATORES_SEMANA[datas.dayofweek]
    if mes_fator is not None:
        valores = valores * np.array([mes_fator.get(m, 1.0) for m in datas.month])
    if crescimento_anual:
        anos = (np.arange(n_dias) - (n_dias - 1)) / 365
        valores = valores * (1 + crescimento_anual) ** anos
    if ruido_seed is not None:
        valores = np.random.default_rng(ruido_seed).poisson(valores).astype(float)
    return pd.DataFrame(
        {"data": datas, "sku": sku, "canal": "Shopee", "quantidade": valores, "preco_unitario": 10.0}
    )


def test_fator_semanal_recuperado_e_aplicado_nas_datas_futuras():
    r = prever_demanda(_serie("A", 112, 50.0), HOJE, horizonte_dias=14)
    assert np.allclose(r.fatores_semanais[0], FATORES_SEMANA, rtol=0.01)
    futuro = pd.date_range(HOJE, periods=14)
    sabado = int(np.where(futuro.dayofweek == 5)[0][0])
    domingo = int(np.where(futuro.dayofweek == 6)[0][0])
    assert r.diaria[0, sabado] == pytest.approx(75.0, rel=0.02)
    assert r.diaria[0, domingo] == pytest.approx(35.0, rel=0.02)
    assert r.detalhes.loc[0, "demanda_base"] == pytest.approx(50.0, rel=0.01)


def test_sku_de_pouco_volume_herda_fator_semanal_da_categoria():
    grande = _serie("GRANDE", 112, 200.0, ruido_seed=1)
    pequeno = _serie("PEQ", 112, 0.3, semana=False, ruido_seed=2)  # sem padrão próprio confiável
    r = prever_demanda(
        pd.concat([grande, pequeno]), HOJE, categorias={"GRANDE": "Eletrônicos", "PEQ": "Eletrônicos"}
    )
    d = r.detalhes.set_index("sku")
    assert d.loc["PEQ", "sazonal_nivel_herdado"] == "Eletrônicos"
    assert d.loc["PEQ", "sazonal_semanal_peso_sku"] < 0.35
    assert d.loc["GRANDE", "sazonal_semanal_peso_sku"] > 0.95
    i = list(r.skus).index("PEQ")
    assert r.fatores_semanais[i, 5] > 1.25  # sábado herdado (1,5 na categoria)


def test_sku_sem_categoria_herda_da_loja():
    r = prever_demanda(_serie("A", 112, 20.0), HOJE)
    assert r.detalhes.loc[0, "sazonal_nivel_herdado"] == "loja (todos os SKUs)"
    assert r.detalhes.loc[0, "categoria"] is None


def test_categoria_lida_da_coluna_de_vendas_quando_nao_informada():
    vendas = _serie("A", 30, 5.0)
    vendas["categoria"] = "Casa"
    r = prever_demanda(vendas, HOJE)
    assert r.detalhes.loc[0, "categoria"] == "Casa"


def test_categorias_do_estoque_tem_prioridade_sobre_vendas():
    vendas = _serie("A", 30, 5.0)
    vendas["categoria"] = "Casa"
    r = prever_demanda(vendas, HOJE, categorias={"A": "Cozinha"})
    assert r.detalhes.loc[0, "categoria"] == "Cozinha"


NOVEMBRO_DEZEMBRO = {11: 1.5, 12: 1.3, 1: 0.8}


def test_fator_anual_recuperado_com_dois_anos_e_tendencia():
    vendas = _serie("A", 730, 40.0, mes_fator=NOVEMBRO_DEZEMBRO, crescimento_anual=0.20)
    r = prever_demanda(vendas, HOJE, horizonte_dias=60)
    fatores = r.fatores_anuais[0]
    # Os fatores verdadeiros normalizados pela média dos 12 meses.
    verdadeiros = np.array([NOVEMBRO_DEZEMBRO.get(m, 1.0) for m in range(1, 13)])
    verdadeiros = verdadeiros / verdadeiros.mean()
    assert np.allclose(fatores, verdadeiros, rtol=0.06)
    assert bool(r.detalhes.loc[0, "sazonal_anual_calculada"])
    # Outubro -> novembro: a previsão sobe junto com o fator do mês.
    futuro = pd.date_range(HOJE, periods=60)
    media_out = r.diaria[0, futuro.month == 10].mean()
    media_nov = r.diaria[0, futuro.month == 11].mean()
    assert media_nov / media_out == pytest.approx(1.5, rel=0.08)


def test_sem_doze_meses_nao_ha_fator_anual():
    r = prever_demanda(_serie("A", 300, 10.0, mes_fator=NOVEMBRO_DEZEMBRO), HOJE)
    assert np.allclose(r.fatores_anuais, 1.0)
    assert not bool(r.detalhes.loc[0, "sazonal_anual_calculada"])


def test_sku_novo_herda_fator_anual_da_categoria():
    antigo = _serie("ANTIGO", 730, 30.0, mes_fator=NOVEMBRO_DEZEMBRO)
    novo = _serie("NOVO", 60, 5.0)
    r = prever_demanda(
        pd.concat([antigo, novo]), HOJE, horizonte_dias=60, categorias={"ANTIGO": "Brinquedos", "NOVO": "Brinquedos"}
    )
    i = list(r.skus).index("NOVO")
    assert r.detalhes.loc[i, "sazonal_anual_peso_sku"] == 0.0
    assert bool(r.detalhes.loc[i, "sazonal_anual_calculada"])
    assert r.fatores_anuais[i, 10] / r.fatores_anuais[i, 9] == pytest.approx(1.5, rel=0.05)
