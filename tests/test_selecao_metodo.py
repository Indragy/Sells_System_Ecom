"""Item 10 (G9): método por SKU escolhido pelo menor erro recente."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import analysis  # noqa: E402
import selecao_metodo as sm  # noqa: E402

HOJE = pd.Timestamp("2026-10-01")


def _serie(valores) -> pd.Series:
    valores = np.asarray(valores, dtype=float)
    return pd.Series(valores, index=pd.date_range(end=HOJE - pd.Timedelta(days=1), periods=len(valores), freq="D"))


def _sem_evento(_origem):
    return 1.0


def test_serie_estavel_fica_no_padrao_com_a_media():
    rng = np.random.default_rng(1)
    e = sm.escolher(_serie(rng.poisson(10, 200)), HOJE, [], _sem_evento)
    assert e is not None and e.metodo == sm.PADRAO
    assert e.taxa_diaria == pytest.approx(10, rel=0.1)
    assert e.origens == sm.N_ORIGENS


def test_mudanca_de_nivel_troca_para_metodo_que_reage_mais_rapido():
    # 90 dias a 5/dia e depois 150 dias a 20/dia: a média de 12 semanas
    # atrasa nas origens perto da virada; a de 4 semanas erra bem menos.
    e = sm.escolher(_serie([5.0] * 90 + [20.0] * 150), HOJE, [], _sem_evento)
    assert e is not None and e.metodo == "media_4_semanas"
    assert e.taxa_diaria == pytest.approx(20)
    assert e.erros["media_4_semanas"] <= sm.MARGEM_TROCA * e.erros[sm.PADRAO]


def test_sem_historico_para_avaliar_devolve_none():
    assert sm.escolher(_serie([3.0] * 60), HOJE, [], _sem_evento) is None
    assert sm.escolher(pd.Series(dtype=float), HOJE, [], _sem_evento) is None


def test_ano_anterior_so_com_um_ano_e_dois_meses_de_historico():
    curto = sm.escolher(_serie([4.0] * 300), HOJE, [], _sem_evento)
    assert curto.erros["ano_anterior"] is None
    longo = sm.escolher(_serie([4.0] * 540), HOJE, [], _sem_evento)
    assert longo.erros["ano_anterior"] == 0.0


def test_candidato_nao_ve_o_futuro_da_origem():
    rng = np.random.default_rng(2)
    v = rng.poisson(8, 300).astype(float)
    evento = np.zeros(len(v), dtype=bool)
    antes = sm.candidatos(v, evento, 0, 200, 1.0, None)
    v2 = v.copy()
    v2[200:] *= 50
    assert sm.candidatos(v2, evento, 0, 200, 1.0, None) == antes


def test_fator_de_evento_entra_em_todos_os_candidatos_de_media():
    e = sm.escolher(_serie([10.0] * 200), HOJE, [], lambda _o: 2.0)
    assert e.taxa_diaria == pytest.approx(20)


# --------------------------------------------------------------- na análise
def _cenario(n_dias=200, nivel=6.0):
    hoje = pd.Timestamp("2026-10-01")
    rng = np.random.default_rng(5)
    vendas = [
        {"data": hoje - pd.Timedelta(days=i), "sku": "S1", "canal": "Shopee",
         "quantidade": int(rng.poisson(nivel)) + 1, "preco_unitario": 50.0}
        for i in range(1, n_dias + 1)
    ]
    v = pd.DataFrame(vendas)
    v["sku"] = v["sku"].astype("string")
    v["canal"] = v["canal"].astype("string")
    e = pd.DataFrame([{"sku": "S1", "produto": "S1", "estoque_atual": 10, "estoque_minimo": pd.NA,
                       "deposito": "Central", "categoria": "Geral"}])
    e["estoque_minimo"] = e["estoque_minimo"].astype("Int64")
    f = pd.DataFrame([{"sku": "S1", "fornecedor": "F1", "lead_time_dias": 15, "lead_time_maximo_dias": 15,
                       "quantidade_minima_pedido": 1, "custo_unitario": 10.0, "ativo": True}])
    return v, e, f, hoje


def test_analise_registra_o_metodo_escolhido_e_os_erros():
    v, e, f, hoje = _cenario()
    linha = analysis.analisar_skus(v, e, f, hoje=hoje).resumo.iloc[0]
    fatores = linha["fatores_previsao"]
    assert fatores["metodo_escolhido"] in sm.NOMES
    assert set(fatores["erros_recentes"]) == set(sm.NOMES)
    # Piso e teto continuam valendo para o método escolhido.
    assert float(linha["piso_previsao"]) - 1e-3 <= linha["velocidade_referencia"]
    assert linha["velocidade_referencia"] <= float(linha["piso_previsao"]) * 1.25 + 1e-3


def test_seletor_desligado_nao_muda_nada(monkeypatch):
    v, e, f, hoje = _cenario()
    monkeypatch.setattr(analysis, "SELECAO_METODO_LIGADA", False)
    linha = analysis.analisar_skus(v, e, f, hoje=hoje).resumo.iloc[0]
    assert "metodo_escolhido" not in (linha["fatores_previsao"] or {})


def test_falha_no_seletor_mantem_o_motor_e_avisa(monkeypatch):
    v, e, f, hoje = _cenario()
    monkeypatch.setattr(analysis, "SELECAO_METODO_LIGADA", False)
    sem = analysis.analisar_skus(v, e, f, hoje=hoje).resumo.iloc[0]

    def quebra(*_a, **_k):
        raise RuntimeError("falha simulada")

    monkeypatch.setattr(analysis, "SELECAO_METODO_LIGADA", True)
    monkeypatch.setattr(sm, "escolher_arrays", quebra)
    com = analysis.analisar_skus(v, e, f, hoje=hoje).resumo.iloc[0]
    assert com["velocidade_referencia"] == pytest.approx(sem["velocidade_referencia"])
    assert "seleção de método" in " ".join(com["avisos_previsao"])


def test_candidato_motor_quando_informado_pode_vencer():
    # Série em rampa: as médias atrasam; um "motor" que acerta a rampa vence.
    v = np.arange(1, 241, dtype=float)
    s = _serie(v)
    base = s.index.min()

    def motor(origem):
        return float((origem - base).days + 15.5)  # média exata dos 30 dias seguintes

    e = sm.escolher(s, HOJE, [], _sem_evento, taxa_motor=motor, taxa_motor_hoje=255.5)
    assert e.metodo == "motor_alfred" and e.erros["motor_alfred"] == 0.0
    assert e.taxa_diaria == pytest.approx(255.5)
