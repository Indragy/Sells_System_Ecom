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


# ---------------------------------------------------------------------------
# Promoções
# ---------------------------------------------------------------------------


def _com_promocoes(sku: str, n_dias: int, nivel: float, lift: float, a_cada: int = 15, duracao: int = 3,
                   crescimento_diario: float = 0.0, coluna: bool = True, desconto: float = 0.2,
                   fim: pd.Timestamp = HOJE) -> pd.DataFrame:
    datas = pd.date_range(end=fim - pd.Timedelta(days=1), periods=n_dias, freq="D")
    t = np.arange(n_dias)
    em_promo = (t % a_cada) < duracao
    qtd = nivel * (1 + crescimento_diario) ** t * np.where(em_promo, lift, 1.0)
    preco = np.where(em_promo, 100.0 * (1 - desconto), 100.0)
    df = pd.DataFrame({"data": datas, "sku": sku, "canal": "Shopee", "quantidade": qtd, "preco_unitario": preco})
    if coluna:
        df["em_promocao"] = pd.array(em_promo, dtype="boolean")
    return df


def _planejada(inicio: str, fim: str, sku=None, categoria=None) -> pd.DataFrame:
    return pd.DataFrame(
        {"sku": [sku], "categoria": [categoria], "data_inicio": [pd.Timestamp(inicio)],
         "data_fim": [pd.Timestamp(fim)], "descricao": ["campanha"]}
    )


def test_lift_medido_na_coluna_e_base_sem_promocao():
    r = prever_demanda(_com_promocoes("A", 200, 10.0, 1.6), HOJE, horizonte_dias=20)
    d = r.detalhes.loc[0]
    assert d["lift_promocao"] == pytest.approx(1.6, rel=0.02)
    assert d["lift_promocao_origem"] == "histórico do próprio SKU"
    assert d["promocao_fonte_historico"] == "coluna em_promocao"
    assert d["demanda_base"] == pytest.approx(10.0, rel=0.01)
    assert np.allclose(r.diaria, 10.0, rtol=0.01)  # nenhuma promoção planejada: nenhum efeito


def test_promocao_planejada_aplica_o_lift_so_nos_dias_dela():
    planejada = _planejada("2026-10-05", "2026-10-07", sku="A")
    r = prever_demanda(_com_promocoes("A", 200, 10.0, 1.6), HOJE, horizonte_dias=20, promocoes_planejadas=planejada)
    futuro = pd.date_range(HOJE, periods=20)
    na_promo = (futuro >= "2026-10-05") & (futuro <= "2026-10-07")
    assert np.allclose(r.diaria[0, na_promo], 16.0, rtol=0.02)
    assert np.allclose(r.diaria[0, ~na_promo], 10.0, rtol=0.02)
    promo = r.detalhes.loc[0, "promocoes_planejadas"][0]
    assert promo["dias_no_horizonte"] == 3
    assert promo["lift_aplicado"] == pytest.approx(1.6, rel=0.02)


def test_lift_nao_confunde_tendencia_com_promocao():
    r = prever_demanda(_com_promocoes("A", 300, 5.0, 1.5, crescimento_diario=0.004), HOJE)
    assert r.detalhes.loc[0, "lift_promocao"] == pytest.approx(1.5, rel=0.04)


def test_sku_com_poucos_dias_de_promocao_herda_lift_da_categoria():
    muitos = _com_promocoes("A", 200, 20.0, 2.0)
    poucos = _com_promocoes("B", 200, 3.0, 1.0, a_cada=100, duracao=2)  # 4 dias de promoção
    r = prever_demanda(pd.concat([muitos, poucos]), HOJE, categorias={"A": "Moda", "B": "Moda"})
    d = r.detalhes.set_index("sku")
    assert d.loc["B", "lift_promocao_origem"] == "categoria Moda"
    assert d.loc["B", "lift_promocao"] > 1.8


def test_sem_historico_de_promocao_nao_aplica_efeito_na_planejada():
    vendas = _vendas("A", [10.0] * 60)  # sem coluna e preço constante
    planejada = _planejada("2026-10-02", "2026-10-04", sku="A")
    r = prever_demanda(vendas, HOJE, horizonte_dias=10, promocoes_planejadas=planejada)
    d = r.detalhes.loc[0]
    assert np.isnan(d["lift_promocao"])
    assert d["promocao_fonte_historico"] is None
    assert d["promocoes_planejadas"][0]["lift_aplicado"] is None
    assert np.allclose(r.diaria, 10.0)


def test_promocao_inferida_pela_queda_de_preco():
    vendas = _com_promocoes("A", 200, 10.0, 1.5, coluna=False, desconto=0.20)
    r = prever_demanda(vendas, HOJE)
    d = r.detalhes.loc[0]
    assert d["promocao_fonte_historico"] == "inferida pelo preço"
    assert d["lift_promocao"] == pytest.approx(1.5, rel=0.02)


def test_desconto_pequeno_nao_e_inferido_como_promocao():
    vendas = _com_promocoes("A", 200, 10.0, 1.5, coluna=False, desconto=0.10)
    r = prever_demanda(vendas, HOJE)
    assert r.detalhes.loc[0, "promocao_fonte_historico"] is None
    assert np.isnan(r.detalhes.loc[0, "lift_promocao"])


def test_promocao_planejada_por_categoria_so_atinge_a_categoria():
    a = _com_promocoes("A", 200, 10.0, 2.0)
    b = _com_promocoes("B", 200, 10.0, 2.0)
    planejada = _planejada("2026-10-02", "2026-10-03", categoria="Moda")
    r = prever_demanda(pd.concat([a, b]), HOJE, horizonte_dias=10, categorias={"A": "Moda", "B": "Casa"},
                       promocoes_planejadas=planejada)
    d = r.detalhes.set_index("sku")
    assert len(d.loc["A", "promocoes_planejadas"]) == 1
    assert d.loc["B", "promocoes_planejadas"] == []
    assert r.diaria[list(r.skus).index("B")].max() == pytest.approx(10.0, rel=0.02)


def test_promocao_planejada_fora_do_horizonte_e_ignorada():
    planejada = _planejada("2027-03-01", "2027-03-05", sku="A")
    r = prever_demanda(_com_promocoes("A", 200, 10.0, 1.6), HOJE, horizonte_dias=20, promocoes_planejadas=planejada)
    assert r.detalhes.loc[0, "promocoes_planejadas"] == []


def test_dia_com_promocao_desconhecida_fica_fora_do_lift():
    vendas = _com_promocoes("A", 200, 10.0, 1.6)
    # Marca como "não sei" alguns dias SEM promoção com venda anormalmente alta:
    # se entrassem como "sem promoção", derrubariam o lift.
    estranhos = vendas.index[(~vendas["em_promocao"].astype(bool)) & (vendas.index % 7 == 4)][:10]
    vendas.loc[estranhos, "quantidade"] = 16.0
    vendas.loc[estranhos, "em_promocao"] = pd.NA
    r = prever_demanda(vendas, HOJE)
    assert r.detalhes.loc[0, "lift_promocao"] == pytest.approx(1.6, rel=0.03)


# ---------------------------------------------------------------------------
# Intermitente (Croston/SBA), erro interno, intervalo, confiança e justificativa
# ---------------------------------------------------------------------------


def test_demanda_intermitente_usa_croston_sba_com_confianca_baixa():
    qtd = ([2.0] + [0.0] * 9) * 18  # 2 unidades a cada 10 dias = 0,2/dia
    r = prever_demanda(_vendas("A", qtd), HOJE)
    d = r.detalhes.loc[0]
    assert d["metodo"] == "croston_sba"
    assert d["confianca"] == "baixa"
    assert not bool(d["tendencia_aplicada"])
    # SBA: (1 − 0,1/2) × 2 ÷ 10 = 0,19/dia (corrige o viés para cima do Croston puro).
    assert d["demanda_base"] == pytest.approx(0.19, rel=0.03)
    assert "intermitente" in " ".join(d["motivos_confianca"])


def test_croston_nao_conta_dia_de_ruptura_como_dia_sem_venda():
    qtd = ([2.0] + [0.0] * 9) * 18
    ruptura = [False] * 140 + [True] * 40
    qtd_com_ruptura = qtd[:140] + [0.0] * 40
    r1 = prever_demanda(_vendas("A", qtd[:140]), HOJE - pd.Timedelta(days=40))
    r2 = prever_demanda(_vendas("A", qtd_com_ruptura, em_ruptura=ruptura), HOJE)
    assert r2.detalhes.loc[0, "demanda_base"] == pytest.approx(r1.detalhes.loc[0, "demanda_base"])


def test_historico_curto_tem_confianca_baixa_mas_nao_usa_sba():
    r = prever_demanda(_vendas("A", [8.0] * 20), HOJE)
    d = r.detalhes.loc[0]
    assert d["metodo"] == "historico_curto"
    assert d["confianca"] == "baixa"
    assert d["demanda_base"] == pytest.approx(8.0)


def test_demanda_estavel_e_volumosa_tem_confianca_alta_e_intervalo_estreito():
    vendas = _vendas("A", list(np.random.default_rng(3).poisson(50, 120).astype(float)))
    r = prever_demanda(vendas, HOJE)
    d = r.detalhes.loc[0]
    assert d["confianca"] == "alta"
    assert d["dias_avaliados_erro"] == 56
    assert d["sigma_erro_diario"] == pytest.approx(np.sqrt(50), rel=0.35)
    assert 0.5 <= d["expoente_erro_horizonte"] <= 1.0
    central, pess, otim = r.intervalo(30)
    assert pess[0] < central[0] < otim[0]
    sigma_30 = d["sigma_erro_semanal"] * (30 / 7) ** d["expoente_erro_horizonte"]
    assert r.sigma_horizonte(30)[0] == pytest.approx(sigma_30)
    assert (otim[0] - central[0]) == pytest.approx(1.2816 * sigma_30)


def test_serie_sem_ruido_tem_erro_zero():
    r = prever_demanda(_vendas("A", [10.0] * 120), HOJE)
    d = r.detalhes.loc[0]
    assert d["sigma_erro_diario"] == pytest.approx(0.0, abs=1e-9)
    assert d["wape_interno"] == pytest.approx(0.0, abs=1e-9)
    central, pess, otim = r.intervalo(10)
    assert pess[0] == pytest.approx(central[0]) and otim[0] == pytest.approx(central[0])


def test_demanda_muito_ruidosa_tem_confianca_baixa():
    vendas = _vendas("A", list(np.random.default_rng(4).poisson(1.2, 120).astype(float)))
    r = prever_demanda(vendas, HOJE)
    d = r.detalhes.loc[0]
    assert d["metodo"] == "media_robusta"
    assert d["confianca"] == "baixa"
    assert "WAPE" in " ".join(d["motivos_confianca"])


def test_vies_positivo_quando_a_demanda_cai_de_repente():
    qtd = [20.0] * 100 + [5.0] * 20  # queda forte nas últimas semanas
    r = prever_demanda(_vendas("A", qtd), HOJE)
    assert r.detalhes.loc[0, "vies_interno"] > 0.2  # o método simplificado superestimou


def test_pessimista_nunca_negativo():
    vendas = _vendas("A", list(np.random.default_rng(5).poisson(0.8, 120).astype(float)))
    r = prever_demanda(vendas, HOJE)
    _, pess, _ = r.intervalo(3)
    assert pess[0] >= 0.0


def test_sem_erro_medido_usa_variacao_de_poisson():
    r = prever_demanda(_vendas("A", [9.0] * 20), HOJE)
    assert r.detalhes.loc[0, "dias_avaliados_erro"] < 14
    assert r.detalhes.loc[0, "sigma_erro_diario"] == pytest.approx(3.0)
    assert r.sigma_horizonte(28)[0] == pytest.approx(np.sqrt(9 * 28))  # Poisson: σ cresce com √dias


def test_erro_persistente_cresce_mais_rapido_com_o_horizonte():
    """Demanda que muda de patamar a cada 4 semanas (erro de nível
    persistente): o erro em 28 dias cresce mais que √(28/7)."""
    rng = np.random.default_rng(9)
    patamares = np.repeat(rng.uniform(10, 40, 8), 28)
    r = prever_demanda(_vendas("A", list(rng.poisson(patamares).astype(float))), HOJE)
    assert r.detalhes.loc[0, "expoente_erro_horizonte"] > 0.6


def test_resumo_traz_justificativa_com_os_numeros_usados():
    r = prever_demanda(_vendas("A", [10.0] * 120), HOJE, horizonte_dias=40)
    resumo = r.resumo(30)
    linha = resumo.iloc[0]
    assert linha["previsao_periodo"] == pytest.approx(300.0)
    assert linha["previsao_diaria_media"] == pytest.approx(10.0)
    texto = linha["justificativa_previsao"]
    assert "demanda base 10,0/dia" in texto
    assert "previsão 10,0/dia em 30 dias" in texto
    assert "total 300" in texto
    assert linha["confianca_previsao"] == "alta"
    assert linha["fatores_aplicados"][0]["fator"] == "demanda_base"


def test_justificativa_mostra_promocao_planejada_e_sazonalidade():
    vendas = _com_promocoes("A", 200, 10.0, 1.6)
    vendas["quantidade"] = vendas["quantidade"] * FATORES_SEMANA[vendas["data"].dt.dayofweek]
    planejada = _planejada("2026-10-05", "2026-10-07", sku="A")
    r = prever_demanda(vendas, HOJE, horizonte_dias=30, promocoes_planejadas=planejada)
    texto = r.resumo(30).iloc[0]["justificativa_previsao"]
    assert "promoção planejada 'campanha' +60% em 3 dia(s) (lift: histórico do próprio SKU)" in texto
    assert "dia da semana de 0,70 (domingo) a 1,50 (sábado)" in texto


def test_aviso_quando_promocao_planejada_nao_pode_ser_aplicada():
    planejada = _planejada("2026-10-02", "2026-10-04", sku="A")
    r = prever_demanda(_vendas("A", [10.0] * 120), HOJE, promocoes_planejadas=planejada)
    avisos = r.resumo(10).iloc[0]["avisos_previsao"]
    assert any("sem histórico de promoção" in a and "não aplicada" in a for a in avisos)


def test_aviso_sem_sazonalidade_anual():
    r = prever_demanda(_vendas("A", [10.0] * 120), HOJE)
    avisos = r.resumo(10).iloc[0]["avisos_previsao"]
    assert any("12 meses" in a for a in avisos)


def test_resumo_de_sku_sem_historico():
    r = prever_demanda(_vendas("A", [5.0] * 60), HOJE, skus=["NOVO"])
    linha = r.resumo(15).iloc[0]
    assert linha["previsao_periodo"] == 0.0
    assert linha["confianca_previsao"] == "baixa"
    assert "sem histórico" in linha["justificativa_previsao"]


def test_dias_ate_consumir_com_demanda_constante_variavel_e_alem_do_horizonte():
    r = prever_demanda(_vendas("A", [10.0] * 60), HOJE, horizonte_dias=10)
    assert r.dias_ate_consumir(np.array([25.0]))[0] == pytest.approx(2.5)
    assert r.dias_ate_consumir(np.array([0.0]))[0] == 0.0
    assert r.dias_ate_consumir(np.array([150.0]))[0] == pytest.approx(15.0)  # 5 dias além do horizonte
    semana = prever_demanda(_serie("B", 112, 50.0), HOJE, horizonte_dias=14)
    acumulado = np.cumsum(semana.diaria[0])
    assert semana.dias_ate_consumir(np.array([acumulado[3]]))[0] == pytest.approx(4.0)


def test_dias_ate_consumir_sem_demanda_prevista_e_nan():
    r = prever_demanda(_vendas("A", [5.0] * 30), HOJE, skus=["NOVO"])
    assert np.isnan(r.dias_ate_consumir(np.array([10.0]))[0])
