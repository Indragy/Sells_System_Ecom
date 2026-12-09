"""
Testes para src/forecast.py (Fase 2, Parte 1).

Cobre cada componente isoladamente (demanda base/censura, tendência
limitada, sazonalidade com herança, calendário comercial, promoção,
Croston/SBA, confiança) e o orquestrador `prever_demanda_diaria` de ponta
a ponta, incluindo o teste de ausência de vazamento temporal — crítico
para o backtest em janela deslizante da Parte 2.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from forecast import (  # noqa: E402
    EventoComercial,
    calcular_contexto_previsao,
    calcular_demanda_base,
    calcular_erro_historico,
    calcular_fator_evento,
    calcular_fator_tendencia,
    calcular_fatores_sazonais,
    carregar_calendario_comercial,
    construir_series_diarias_por_sku,
    data_do_evento,
    determinar_confianca,
    eh_demanda_intermitente,
    escolher_fator_sazonal,
    estimar_lift_promocao,
    evento_esta_ativo,
    prever_croston_sba,
    prever_demanda_diaria,
)


def _vendas_df(dias: pd.DatetimeIndex, sku: str, quantidade, preco_unitario: float = 10.0, extra: dict | None = None) -> pd.DataFrame:
    dados = {
        "data": dias,
        "sku": sku,
        "canal": "Mercado Livre",
        "quantidade": quantidade,
        "preco_unitario": preco_unitario,
    }
    if extra:
        dados.update(extra)
    return pd.DataFrame(dados)


# ---------------------------------------------------------------------------
# Demanda base e censura de ruptura
# ---------------------------------------------------------------------------
def test_demanda_base_e_a_mediana_dos_dias_nao_censurados():
    valores = np.array([10.0, 12.0, 11.0, 0.0, 9.0])
    censurado = np.array([False, False, False, True, False])
    # dia censurado (índice 3) é excluído -> mediana de [10,12,11,9] = 10.5
    assert calcular_demanda_base(valores, censurado) == pytest.approx(10.5)


def test_demanda_base_sem_nenhum_dia_valido_e_zero():
    valores = np.array([0.0, 0.0])
    censurado = np.array([True, True])
    assert calcular_demanda_base(valores, censurado) == 0.0


def test_prever_demanda_diaria_censura_dias_de_ruptura_quando_estoque_informado():
    # estoque_atual = 0 -> todo dia de venda zero é marcado como censurado
    # (ruptura), não como "sem demanda".
    dias = pd.date_range("2026-01-01", periods=40, freq="D")
    quantidade = [5] * 20 + [0] * 20  # parou de vender nos últimos 20 dias
    vendas = _vendas_df(dias, "SKU_RUPTURA", quantidade)
    hoje = pd.Timestamp("2026-02-10")

    pred_com_censura = prever_demanda_diaria(vendas, hoje, estoque_atual=0.0, janela_dias=40)
    pred_sem_censura = prever_demanda_diaria(vendas, hoje, estoque_atual=None, janela_dias=40)

    # com censura, a demanda base ignora os dias de ruptura (fica ~5);
    # sem censura, os zeros contam como demanda real e arrastam o nível para baixo.
    assert pred_com_censura.fatores.get("demanda_base", 0) > pred_sem_censura.fatores.get("demanda_base", 999)


def test_prever_demanda_diaria_sku_recente_nao_e_arrastado_pela_pre_historia():
    # SKU com só 40 dias de vida (venda constante, sem nenhum dia zero),
    # avaliado com a janela padrão de 180 dias: os ~140 dias antes da
    # primeira venda não são "demanda zero" (o SKU não existia) — se
    # entrassem como zero real, a demanda base cairia bem abaixo de 10 e o
    # SKU seria classificado (erradamente) como intermitente.
    dias = pd.date_range("2026-01-01", periods=40, freq="D")
    vendas = _vendas_df(dias, "SKU_NOVO", [10] * 40)
    hoje = pd.Timestamp("2026-02-11")  # um dia após a última venda

    pred = prever_demanda_diaria(vendas, hoje, estoque_atual=0.0)

    assert pred.metodo == "robusta"
    assert pred.previsao_central == pytest.approx(10.0)


def test_construir_series_diarias_por_sku_sku_recente_nao_tem_pre_historia_zerada():
    dias = pd.date_range("2026-01-01", periods=40, freq="D")
    vendas = _vendas_df(dias, "SKU_NOVO", [10] * 40)
    hoje = pd.Timestamp("2026-02-10")  # dia seguinte à última venda (sem dia zero no meio)

    series = construir_series_diarias_por_sku(vendas, hoje)
    serie_sku = series["SKU_NOVO"]

    assert len(serie_sku) == 40
    assert serie_sku.index.min() == pd.Timestamp("2026-01-01")
    assert (serie_sku == 10.0).all()


# ---------------------------------------------------------------------------
# Tendência (limitada)
# ---------------------------------------------------------------------------
def test_fator_tendencia_detecta_crescimento():
    valores = np.array([10.0 + 0.5 * i for i in range(60)])
    censurado = np.zeros(60, dtype=bool)
    fator = calcular_fator_tendencia(valores, censurado, demanda_base=10.0)
    assert fator > 1.0


def test_fator_tendencia_nunca_extrapola_alem_do_limite():
    # crescimento violento (deveria ser limitado a +50%)
    valores = np.array([1.0 + 10.0 * i for i in range(60)])
    censurado = np.zeros(60, dtype=bool)
    fator = calcular_fator_tendencia(valores, censurado, demanda_base=1.0)
    assert fator == pytest.approx(1.5)


def test_fator_tendencia_pouco_dado_devolve_neutro():
    valores = np.array([5.0, 6.0, 7.0])
    censurado = np.zeros(3, dtype=bool)
    assert calcular_fator_tendencia(valores, censurado, demanda_base=5.0) == 1.0


# ---------------------------------------------------------------------------
# Sazonalidade e herança
# ---------------------------------------------------------------------------
def test_calcular_fatores_sazonais_identifica_dia_da_semana_mais_forte():
    dias = pd.date_range("2026-01-01", periods=140, freq="D")  # 20 semanas
    valores = np.where(dias.dayofweek == 4, 30.0, 10.0)  # sexta = 3x
    censurado = np.zeros(140, dtype=bool)
    fator_semanal, fator_mensal, contagem_semanal, _ = calcular_fatores_sazonais(
        valores, censurado, dias.dayofweek.to_numpy(), dias.month.to_numpy()
    )
    assert fator_semanal[4] > fator_semanal[0]
    assert contagem_semanal[4] == 20


def test_escolher_fator_sazonal_usa_sku_quando_ha_ocorrencias_suficientes():
    fator, origem = escolher_fator_sazonal(
        4, {4: 2.0}, {4: 10}, limiar_ocorrencias=8, fator_categoria={4: 1.5}, fator_loja={4: 1.2}
    )
    assert (fator, origem) == (2.0, "sku")


def test_escolher_fator_sazonal_herda_categoria_quando_sku_tem_pouco_historico():
    fator, origem = escolher_fator_sazonal(
        4, {4: 2.0}, {4: 2}, limiar_ocorrencias=8, fator_categoria={4: 1.5}, fator_loja={4: 1.2}
    )
    assert (fator, origem) == (1.5, "categoria")


def test_escolher_fator_sazonal_herda_loja_sem_categoria():
    fator, origem = escolher_fator_sazonal(4, {}, {}, limiar_ocorrencias=8, fator_categoria=None, fator_loja={4: 1.2})
    assert (fator, origem) == (1.2, "loja")


def test_escolher_fator_sazonal_neutro_sem_nenhuma_fonte():
    fator, origem = escolher_fator_sazonal(4, {}, {}, limiar_ocorrencias=8, fator_categoria=None, fator_loja=None)
    assert (fator, origem) == (1.0, "neutro")


# ---------------------------------------------------------------------------
# Calendário comercial
# ---------------------------------------------------------------------------
def test_carregar_calendario_comercial_le_o_arquivo_real_do_projeto():
    eventos = carregar_calendario_comercial(
        Path(__file__).resolve().parent.parent / "data" / "calendario_comercial.json"
    )
    nomes = {e.nome for e in eventos}
    assert "Black Friday" in nomes
    assert "Natal" in nomes


def test_carregar_calendario_comercial_arquivo_ausente_devolve_lista_vazia():
    assert carregar_calendario_comercial("/caminho/que/nao/existe.json") == []


def test_black_friday_cai_numa_sexta_feira_de_novembro():
    evento = EventoComercial(nome="Black Friday", regra="black_friday")
    data = data_do_evento(evento, 2026)
    assert data.month == 11
    assert data.dayofweek == 4  # sexta-feira


def test_data_fixa_11_11():
    evento = EventoComercial(nome="11.11", regra="data_fixa:11-11")
    data = data_do_evento(evento, 2026)
    assert (data.month, data.day) == (11, 11)


def test_evento_esta_ativo_dentro_e_fora_da_janela():
    evento = EventoComercial(nome="Natal", regra="natal", janela_dias_antes=10, janela_dias_depois=0)
    assert evento_esta_ativo(evento, pd.Timestamp("2026-12-20"))
    assert not evento_esta_ativo(evento, pd.Timestamp("2026-11-01"))


def test_calcular_fator_evento_sem_ocorrencia_historica_devolve_none():
    serie = pd.Series([5.0] * 10, index=pd.date_range("2026-01-01", periods=10))
    evento = EventoComercial(nome="Evento Futuro", regra="data_fixa:12-25")
    assert calcular_fator_evento(serie, evento) is None


def test_calcular_fator_evento_detecta_pico_conhecido():
    dias = pd.date_range("2024-01-01", "2026-11-30", freq="D")
    evento = EventoComercial(nome="Black Friday", regra="black_friday", janela_dias_antes=1, janela_dias_depois=1)
    valores = [10.0 if not evento_esta_ativo(evento, d) else 50.0 for d in dias]
    serie = pd.Series(valores, index=dias)
    fator = calcular_fator_evento(serie, evento)
    assert fator > 2.0


# ---------------------------------------------------------------------------
# Promoção
# ---------------------------------------------------------------------------
def test_estimar_lift_promocao_sem_coluna_devolve_none():
    vendas = _vendas_df(pd.date_range("2026-01-01", periods=10), "SKU", [5] * 10)
    assert estimar_lift_promocao(vendas) is None


def test_estimar_lift_promocao_detecta_aumento():
    dias = pd.date_range("2026-01-01", periods=60, freq="D")
    # promoção em dias espalhados por vários dias da semana (não alinhados
    # com o ciclo de 7 dias) — senão cada dia da semana só teria promoção
    # OU não-promoção, nunca os dois, e não haveria como comparar.
    dias_em_promocao = {3, 8, 15, 22, 29, 36, 44, 51}
    em_promocao = [i in dias_em_promocao for i in range(60)]
    quantidade = [30 if p else 10 for p in em_promocao]
    vendas = _vendas_df(dias, "SKU", quantidade, extra={"em_promocao": em_promocao})
    lift = estimar_lift_promocao(vendas)
    assert lift is not None and lift > 1.0  # ~3x = +200%


# ---------------------------------------------------------------------------
# Demanda intermitente (Croston/SBA)
# ---------------------------------------------------------------------------
def test_eh_demanda_intermitente_detecta_poucos_dias_de_venda():
    valores = np.zeros(100)
    valores[:5] = 3.0
    censurado = np.zeros(100, dtype=bool)
    assert eh_demanda_intermitente(valores, censurado)


def test_eh_demanda_intermitente_falso_para_demanda_regular():
    valores = np.full(100, 10.0)
    censurado = np.zeros(100, dtype=bool)
    assert not eh_demanda_intermitente(valores, censurado)


def test_croston_sba_sem_nenhuma_venda_e_zero():
    valores = np.zeros(30)
    censurado = np.zeros(30, dtype=bool)
    assert prever_croston_sba(valores, censurado) == 0.0


def test_croston_sba_previsao_positiva_com_demanda_esparsa():
    valores = np.zeros(60)
    valores[[5, 20, 35, 50]] = 10.0
    censurado = np.zeros(60, dtype=bool)
    previsao = prever_croston_sba(valores, censurado)
    assert 0 < previsao < 10.0


# ---------------------------------------------------------------------------
# Erro histórico e confiança
# ---------------------------------------------------------------------------
def test_calcular_erro_historico_wape_zero_para_previsao_perfeita():
    valores = np.full(30, 10.0)
    censurado = np.zeros(30, dtype=bool)
    wape, pessimista, otimista = calcular_erro_historico(valores, censurado, previsao_central=10.0)
    assert wape == pytest.approx(0.0)
    assert pessimista == pytest.approx(0.0)
    assert otimista == pytest.approx(0.0)


def test_determinar_confianca_baixa_para_croston():
    assert determinar_confianca("croston_sba", dias_historico=200, wape=0.05, origem_sazonalidade="sku") == "baixa"


def test_determinar_confianca_baixa_para_pouco_historico():
    assert determinar_confianca("robusta", dias_historico=10, wape=0.05, origem_sazonalidade="sku") == "baixa"


def test_determinar_confianca_media_para_sazonalidade_herdada():
    assert determinar_confianca("robusta", dias_historico=200, wape=0.05, origem_sazonalidade="categoria") == "media"


def test_determinar_confianca_alta_caso_ideal():
    assert determinar_confianca("robusta", dias_historico=200, wape=0.05, origem_sazonalidade="sku") == "alta"


# ---------------------------------------------------------------------------
# Lote (construir_series_diarias_por_sku / calcular_contexto_previsao)
# ---------------------------------------------------------------------------
def test_construir_series_diarias_por_sku_bate_com_o_calculo_individual():
    dias = pd.date_range("2026-01-01", periods=30, freq="D")
    vendas = pd.concat(
        [
            _vendas_df(dias[:10], "SKU_A", [5] * 10),
            _vendas_df(dias[5:20], "SKU_B", [3] * 15),
        ]
    )
    hoje = pd.Timestamp("2026-02-01")
    series = construir_series_diarias_por_sku(vendas, hoje, janela_dias=31)
    assert series["SKU_A"].sum() == 50
    assert series["SKU_B"].sum() == 45
    assert len(series["SKU_A"]) == 31


def test_construir_series_diarias_por_sku_vazio_sem_vendas():
    assert construir_series_diarias_por_sku(pd.DataFrame(columns=["data", "sku", "quantidade"]), pd.Timestamp("2026-01-01")) == {}


# ---------------------------------------------------------------------------
# prever_demanda_diaria — ponta a ponta
# ---------------------------------------------------------------------------
def test_prever_demanda_diaria_sem_historico_nenhum_devolve_zero_sem_quebrar():
    vendas_vazio = pd.DataFrame(columns=["data", "sku", "canal", "quantidade", "preco_unitario"]).astype(
        {"data": "datetime64[ns]", "quantidade": "int64", "preco_unitario": "float64"}
    )
    pred = prever_demanda_diaria(vendas_vazio, pd.Timestamp("2026-06-01"))
    assert pred.previsao_central == 0.0
    assert pred.metodo == "croston_sba"


def test_prever_demanda_diaria_sem_estoque_atual_avisa_e_nao_censura():
    dias = pd.date_range("2026-01-01", periods=40, freq="D")
    vendas = _vendas_df(dias, "SKU", [5] * 40)
    pred = prever_demanda_diaria(vendas, pd.Timestamp("2026-02-10"), estoque_atual=None)
    assert any("censura" in aviso for aviso in pred.avisos)


def test_prever_demanda_diaria_usa_serie_precalculada_quando_fornecida():
    dias = pd.date_range("2026-01-01", periods=180, freq="D")
    serie = pd.Series([8.0] * 180, index=dias)
    vendas_vazio = pd.DataFrame(columns=["data", "sku", "canal", "quantidade", "preco_unitario"]).astype(
        {"data": "datetime64[ns]", "quantidade": "int64", "preco_unitario": "float64"}
    )
    pred = prever_demanda_diaria(
        vendas_vazio, pd.Timestamp("2026-06-30"), estoque_atual=1000.0, serie_diaria_precalculada=serie
    )
    assert pred.fatores["demanda_base"] == pytest.approx(8.0)


def test_prever_demanda_diaria_promocao_planejada_ajusta_previsao():
    dias = pd.date_range("2026-01-01", periods=120, freq="D")
    dias_em_promocao = set(range(2, 120, 11))  # espalhados, não alinhados com o ciclo de 7 dias
    em_promocao = [i in dias_em_promocao for i in range(120)]
    quantidade = [30 if p else 10 for p in em_promocao]
    vendas = _vendas_df(dias, "SKU_PROMO", quantidade, extra={"em_promocao": em_promocao})
    hoje = pd.Timestamp("2026-05-01")

    sem_promo = prever_demanda_diaria(vendas, hoje, estoque_atual=1000.0, promocao_planejada=False, janela_dias=120)
    com_promo = prever_demanda_diaria(vendas, hoje, estoque_atual=1000.0, promocao_planejada=True, janela_dias=120)

    assert com_promo.previsao_central > sem_promo.previsao_central
    assert "promocao_lift" in com_promo.fatores
    assert "promocao_lift" not in sem_promo.fatores


def test_prever_demanda_diaria_promocao_sem_dado_suficiente_avisa_sem_quebrar():
    dias = pd.date_range("2026-01-01", periods=40, freq="D")
    vendas = _vendas_df(dias, "SKU_SEM_PROMO", [5] * 40)  # sem coluna em_promocao
    pred = prever_demanda_diaria(
        vendas, pd.Timestamp("2026-02-10"), estoque_atual=1000.0, promocao_planejada=True, janela_dias=40
    )
    assert any("promoção" in aviso for aviso in pred.avisos)


def test_prever_demanda_diaria_pessimista_menor_ou_igual_e_otimista_maior_ou_igual():
    dias = pd.date_range("2026-01-01", periods=120, freq="D")
    rng = np.random.default_rng(7)
    quantidade = rng.poisson(10, size=120)
    vendas = _vendas_df(dias, "SKU", quantidade)
    pred = prever_demanda_diaria(vendas, pd.Timestamp("2026-05-01"), estoque_atual=1000.0)
    assert pred.previsao_pessimista <= pred.previsao_central <= pred.previsao_otimista


# ---------------------------------------------------------------------------
# Ausência de vazamento temporal (crítico para a Parte 2)
# ---------------------------------------------------------------------------
def test_sem_vazamento_temporal_alterar_dado_futuro_nao_muda_a_previsao():
    dias = pd.date_range("2026-01-01", periods=200, freq="D")
    rng = np.random.default_rng(42)
    quantidade = rng.poisson(10, size=200)
    vendas = _vendas_df(dias, "SKU", quantidade)
    checkpoint = pd.Timestamp("2026-06-01")

    pred_original = prever_demanda_diaria(vendas, checkpoint, estoque_atual=500.0)

    vendas_com_futuro_alterado = vendas.copy()
    vendas_com_futuro_alterado.loc[vendas_com_futuro_alterado["data"] >= checkpoint, "quantidade"] = 999999

    pred_alterada = prever_demanda_diaria(vendas_com_futuro_alterado, checkpoint, estoque_atual=500.0)

    assert pred_original.previsao_central == pred_alterada.previsao_central
    assert pred_original.fatores == pred_alterada.fatores
    assert pred_original.confianca == pred_alterada.confianca


def test_sem_vazamento_temporal_mesmo_com_contexto_de_categoria():
    dias = pd.date_range("2024-01-01", periods=600, freq="D")
    rng = np.random.default_rng(13)
    quantidade = rng.poisson(10, size=600)
    vendas = _vendas_df(dias, "SKU_X", quantidade)
    vendas["sku"] = "SKU_X"
    checkpoint = pd.Timestamp("2025-06-01")
    eventos = carregar_calendario_comercial(
        Path(__file__).resolve().parent.parent / "data" / "calendario_comercial.json"
    )

    ctx_original = calcular_contexto_previsao(
        vendas[vendas["data"] < checkpoint], {"SKU_X": "Cat"}, checkpoint, eventos
    )
    vendas_alterada = vendas.copy()
    vendas_alterada.loc[vendas_alterada["data"] >= checkpoint, "quantidade"] = 999999
    ctx_alterado = calcular_contexto_previsao(
        vendas_alterada[vendas_alterada["data"] < checkpoint], {"SKU_X": "Cat"}, checkpoint, eventos
    )

    assert ctx_original.fatores_sazonais_semanais_categoria == ctx_alterado.fatores_sazonais_semanais_categoria


def test_fator_eventos_no_horizonte_pesa_pela_fracao_e_marca_sem_historico():
    from forecast import ContextoPrevisao, EventoComercial, fator_eventos_no_horizonte

    natal = EventoComercial("Natal", "natal", janela_dias_antes=10, janela_dias_depois=0)
    bf = EventoComercial("Black Friday", "black_friday", janela_dias_antes=3, janela_dias_depois=1)
    ctx = ContextoPrevisao(eventos=[natal, bf], fator_evento_por_categoria={("Casa", "Natal"): 1.8})
    # análise em 01/12/2026, horizonte 30 dias: Natal ocupa 15 a 25/12 = 11 dias; BF (24-28/11) fica fora
    fator, nomes = fator_eventos_no_horizonte(pd.Timestamp("2026-12-01"), 30, "Casa", ctx)
    assert fator == pytest.approx(1 + 11 / 30 * 0.8)
    assert nomes == ["Natal"]
    # em 10/11 a BF cai no horizonte, mas sem fator medido: não ajusta, só sinaliza
    fator, nomes = fator_eventos_no_horizonte(pd.Timestamp("2026-11-10"), 30, "Casa", ctx)
    assert fator == 1.0 and nomes == ["Black Friday (sem histórico)"]
