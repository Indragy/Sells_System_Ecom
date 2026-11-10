"""Previsão (src/forecast.py) contra um histórico SINTÉTICO com padrões
conhecidos (src/dados_sinteticos.py, trazido da Fase 2 alternativa).

Mede a precisão atual e trava regressões: se uma mudança piorar a previsão,
estes testes falham. Medição de referência (seed 42, 24 SKUs, previsão
de 30 dias a partir de 01/09/2026): erro agregado (WAPE) de 22,3% nos SKUs
regulares. A Fase 2 alternativa (branch, tag fase2-alternativa) mede 11,1%
nos mesmos dados — ver o relatório de progresso.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import forecast as f  # noqa: E402
from dados_sinteticos import gerar_historico_sintetico  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def cenario():
    dados = gerar_historico_sintetico(n_skus_por_categoria=6, dias=800, seed=42)
    corte = dados.hoje - pd.Timedelta(days=30)
    vendas = dados.vendas[dados.vendas["data"] < corte]
    categorias = dict(zip(dados.estoque["sku"], dados.estoque["categoria"], strict=False))
    eventos = f.carregar_calendario_comercial(RAIZ / "data" / "calendario_comercial.json")
    contexto = f.calcular_contexto_previsao(vendas, categorias, corte, eventos)
    previsoes = {
        sku: f.prever_demanda_diaria(vendas[vendas["sku"] == sku], corte, categoria=categorias[sku], contexto=contexto)
        for sku in dados.verdade["skus"]
    }
    return dados, corte, vendas, previsoes


def test_erro_da_previsao_de_30_dias_nao_piora(cenario):
    dados, corte, _, previsoes = cenario
    regulares = [s for s, v in dados.verdade["skus"].items() if not v["intermitente"] and not v["lancamento"]]
    janela = dados.demanda[(dados.demanda["data"] >= corte) & (dados.demanda["data"] < corte + pd.Timedelta(days=30))]
    real = janela.groupby("sku")["quantidade"].sum()
    erro = sum(abs(previsoes[s].previsao_central * 30 - real[s]) for s in regulares) / real[regulares].sum()
    assert erro < 0.25  # medido hoje: 0,223


def test_maioria_dos_intermitentes_usa_croston(cenario):
    dados, _, _, previsoes = cenario
    intermitentes = [s for s, v in dados.verdade["skus"].items() if v["intermitente"]]
    assert intermitentes
    com_croston = sum(previsoes[s].metodo == "croston_sba" for s in intermitentes)
    assert com_croston / len(intermitentes) >= 0.6


def test_regulares_nunca_sao_tratados_como_intermitentes(cenario):
    dados, _, _, previsoes = cenario
    regulares = [s for s, v in dados.verdade["skus"].items() if not v["intermitente"] and not v["lancamento"]]
    assert all(previsoes[s].metodo == "robusta" for s in regulares)


def test_aumento_por_promocao_e_recuperado_na_ordem_certa(cenario):
    dados, _, vendas, _ = cenario
    por_categoria: dict[str, list[float]] = {}
    for sku, info in dados.verdade["skus"].items():
        aumento = f.estimar_lift_promocao(vendas[vendas["sku"] == sku])
        if aumento is not None:
            por_categoria.setdefault(info["categoria"], []).append(aumento)
    for categoria, aumentos in por_categoria.items():
        real = dados.verdade["categorias"][categoria]["lift"] - 1.0  # a função devolve o aumento (+0,8 = +80%)
        assert float(np.median(aumentos)) == pytest.approx(real, abs=0.25), categoria
