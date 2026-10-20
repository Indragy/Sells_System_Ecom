"""
A previsão recupera os padrões que foram COLOCADOS no histórico sintético
(src/dados_sinteticos.py): sazonalidade semanal e anual por categoria,
efeito da Black Friday, lift de promoção, tendência, rupturas censuradas e
SKUs intermitentes. Tolerâncias explícitas em cada teste: os dados são
Poisson (ruído real), não séries exatas.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from calendario_comercial import interpretar_calendario  # noqa: E402
from dados_sinteticos import BLACK_FRIDAY, gerar_historico_sintetico  # noqa: E402
from forecast import prever_demanda  # noqa: E402


@pytest.fixture(scope="module")
def dados():
    return gerar_historico_sintetico(seed=42)


@pytest.fixture(scope="module")
def previsao(dados):
    return prever_demanda(
        dados.vendas,
        dados.hoje,
        horizonte_dias=90,
        categorias=dict(zip(dados.estoque["sku"], dados.estoque["categoria"])),
        calendario=interpretar_calendario({"datas": [BLACK_FRIDAY]}),
    )


def _indices(previsao, dados, categoria, incluir_intermitentes=False):
    return [
        i
        for i, sku in enumerate(previsao.skus)
        if dados.verdade["skus"][sku]["categoria"] == categoria
        and (incluir_intermitentes or not dados.verdade["skus"][sku]["intermitente"])
    ]


@pytest.mark.parametrize("categoria", ["Eletrônicos", "Casa", "Moda", "Brinquedos"])
def test_recupera_sazonalidade_semanal_da_categoria(dados, previsao, categoria):
    idx = _indices(previsao, dados, categoria)
    recuperado = previsao.fatores_semanais[idx].mean(axis=0)
    verdadeiro = dados.verdade["categorias"][categoria]["semanal"]
    assert np.abs(recuperado - verdadeiro).max() < 0.08
    assert int(np.argmax(recuperado)) == int(np.argmax(verdadeiro))  # o pico cai no dia certo


@pytest.mark.parametrize(
    "categoria, mes_pico",
    [("Eletrônicos", 11), ("Casa", 5), ("Moda", 12), ("Brinquedos", 10)],
)
def test_recupera_sazonalidade_anual_da_categoria(dados, previsao, categoria, mes_pico):
    idx = _indices(previsao, dados, categoria)
    recuperado = previsao.fatores_anuais[idx].mean(axis=0)
    verdadeiro = dados.verdade["categorias"][categoria]["mensal_normalizado"]
    # O encolhimento puxa picos um pouco para 1: tolera 18% no mês de pico
    # e 8% nos demais, mas o pico tem que estar lá e com o sinal certo.
    assert recuperado[mes_pico - 1] == pytest.approx(verdadeiro[mes_pico - 1], rel=0.18)
    assert recuperado[mes_pico - 1] > 1.15
    outros = [m for m in range(12) if abs(verdadeiro[m] - verdadeiro.min()) < 1e-9 or verdadeiro[m] < 1.0]
    assert np.abs(recuperado[outros] - verdadeiro[outros]).max() < 0.10


@pytest.mark.parametrize("categoria", ["Eletrônicos", "Casa", "Moda", "Brinquedos"])
def test_recupera_efeito_da_black_friday_por_categoria(dados, previsao, categoria):
    idx = _indices(previsao, dados, categoria)
    evento = previsao.detalhes.iloc[idx[0]]["datas_comerciais"][0]
    assert evento["nome"] == "Black Friday"
    assert evento["origem"] == f"medido na categoria {categoria}"
    assert evento["fator"] == pytest.approx(dados.verdade["categorias"][categoria]["black_friday"], rel=0.08)


@pytest.mark.parametrize("categoria", ["Eletrônicos", "Casa", "Moda", "Brinquedos"])
def test_recupera_lift_de_promocao(dados, previsao, categoria):
    idx = _indices(previsao, dados, categoria)
    lifts = previsao.detalhes.iloc[idx]["lift_promocao"].dropna()
    assert len(lifts) > 0
    assert lifts.median() == pytest.approx(dados.verdade["categorias"][categoria]["lift"], rel=0.06)


def test_sinal_da_tendencia_bate_com_o_crescimento_real(dados, previsao):
    acertos, total = 0, 0
    for i, sku in enumerate(previsao.skus):
        v = dados.verdade["skus"][sku]
        d = previsao.detalhes.iloc[i]
        if v["intermitente"] or v["lancamento"] or abs(v["crescimento_anual"]) < 0.25 or not d["tendencia_aplicada"]:
            continue
        total += 1
        acertos += (d["tendencia_razao_28d"] > 1) == (v["crescimento_anual"] > 0)
    assert total >= 5
    # Em 4 semanas, 25%/ano vira ~2% — o sinal pode se perder no ruído
    # Poisson e no efeito sazonal residual; a maioria precisa acertar.
    assert acertos / total >= 0.6


def test_intermitentes_usam_croston_e_tem_confianca_baixa(dados, previsao):
    det = previsao.detalhes.set_index("sku")
    intermitentes = [s for s, v in dados.verdade["skus"].items() if v["intermitente"]]
    assert intermitentes
    assert (det.loc[intermitentes, "metodo"] == "croston_sba").all()
    assert (det.loc[intermitentes, "confianca"] == "baixa").all()


def test_rupturas_do_historico_sao_excluidas(dados, previsao):
    det = previsao.detalhes.set_index("sku")
    com_ruptura = {s: v["dias_ruptura"] for s, v in dados.verdade["skus"].items() if v["dias_ruptura"]}
    assert com_ruptura
    for sku, dias in com_ruptura.items():
        assert det.loc[sku, "dias_ruptura_informados"] == dias


def test_nivel_previsto_proximo_da_demanda_real_dos_proximos_dias(dados):
    """Backtest pontual: prevendo a partir de 28 dias atrás, a soma prevista
    para esses 28 dias fica perto da demanda real (WAPE agregado < 15%)."""
    origem = dados.hoje - pd.Timedelta(days=28)
    r = prever_demanda(
        dados.vendas,
        origem,
        horizonte_dias=28,
        categorias=dict(zip(dados.estoque["sku"], dados.estoque["categoria"])),
        calendario=interpretar_calendario({"datas": [BLACK_FRIDAY]}),
    )
    real = dados.demanda[dados.demanda["data"] >= origem].groupby("sku")["quantidade"].sum()
    previsto = pd.Series(r.soma(28), index=r.skus)
    real = real.reindex(previsto.index, fill_value=0.0)
    wape = (previsto - real).abs().sum() / real.sum()
    assert wape < 0.15
