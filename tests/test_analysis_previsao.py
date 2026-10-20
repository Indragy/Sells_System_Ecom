"""
Integração da previsão de demanda (src/forecast.py) em analysis.analisar_skus
(Fase 2): ponto de pedido, quantidade sugerida, cobertura e estoque de
segurança passam a usar a demanda PREVISTA, com a média móvel 7/14/30 como
baseline e fallback.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import analysis  # noqa: E402
from analysis import COLUNAS_RESUMO_SKU, Z_POR_CLASSE_ABC, analisar_skus  # noqa: E402

HOJE = pd.Timestamp("2026-10-01")


@pytest.fixture(autouse=True)
def _sem_calendario_comercial(tmp_path, monkeypatch):
    vazio = tmp_path / "vazio.json"
    vazio.write_text('{"datas": []}', encoding="utf-8")
    monkeypatch.setenv("ALFRED_CALENDARIO_COMERCIAL", str(vazio))


def _vendas(sku: str, valores, fim=HOJE, **colunas) -> pd.DataFrame:
    datas = pd.date_range(end=fim - pd.Timedelta(days=1), periods=len(valores), freq="D")
    df = pd.DataFrame({"data": datas, "sku": sku, "canal": "Shopee", "quantidade": list(valores), "preco_unitario": 50.0})
    for nome, v in colunas.items():
        df[nome] = v
    return df


def _estoque(sku="A", estoque_atual=100, estoque_minimo=0, **extra) -> pd.DataFrame:
    linha = {"sku": sku, "produto": f"Produto {sku}", "estoque_atual": estoque_atual,
             "estoque_minimo": estoque_minimo, "deposito": "Central"} | extra
    df = pd.DataFrame([linha])
    df["estoque_minimo"] = df["estoque_minimo"].astype("Int64")
    return df


def _fornecedor(sku="A", lead_time=10, moq=1, custo=20.0) -> pd.DataFrame:
    return pd.DataFrame([{"sku": sku, "fornecedor": "F", "lead_time_dias": lead_time, "lead_time_maximo_dias": lead_time,
                          "quantidade_minima_pedido": moq, "custo_unitario": custo, "ativo": True}])


def test_demanda_constante_da_o_mesmo_resultado_nos_dois_metodos():
    vendas = _vendas("A", [10.0] * 60)
    prev = analisar_skus(vendas, _estoque(estoque_atual=80), _fornecedor(), hoje=HOJE).resumo.iloc[0]
    mm = analisar_skus(vendas, _estoque(estoque_atual=80), _fornecedor(), hoje=HOJE, metodo="media_movel").resumo.iloc[0]
    assert prev["fonte_velocidade"] == "previsao" and mm["fonte_velocidade"] == "media_movel"
    for coluna in ("velocidade_referencia", "ponto_pedido", "quantidade_sugerida", "cobertura_dias", "urgencia"):
        assert prev[coluna] == pytest.approx(mm[coluna]) if isinstance(mm[coluna], float) else prev[coluna] == mm[coluna]


def test_ponto_de_pedido_usa_a_soma_prevista_no_lead_time():
    # Crescimento: a média móvel fica para trás; a previsão acompanha.
    vendas = _vendas("A", [10.0 + 0.2 * t for t in range(120)])
    resultado = analisar_skus(vendas, _estoque(estoque_atual=1000), _fornecedor(lead_time=10), hoje=HOJE)
    linha = resultado.resumo.iloc[0]
    esperado_lt = resultado.previsao.soma(10)[0]
    assert linha["demanda_prevista_lead_time"] == pytest.approx(esperado_lt)
    assert linha["ponto_pedido"] == pytest.approx(esperado_lt + linha["estoque_minimo"])
    assert linha["velocidade_referencia"] > linha["velocidade_media_movel"]


def test_quantidade_sugerida_usa_a_soma_prevista_no_horizonte_de_reposicao():
    vendas = _vendas("A", [10.0 + 0.2 * t for t in range(120)])
    resultado = analisar_skus(vendas, _estoque(estoque_atual=5), _fornecedor(lead_time=10), hoje=HOJE)
    linha = resultado.resumo.iloc[0]
    soma_30 = resultado.previsao.soma(30)[0]
    assert linha["previsao_periodo_dias"] == 30
    assert linha["previsao_periodo"] == pytest.approx(soma_30)
    assert linha["quantidade_sugerida"] == math.ceil(soma_30 + linha["estoque_minimo"] - 5)


def test_promocao_planejada_no_lead_time_antecipa_a_compra():
    vendas = _vendas("A", [10.0] * 200, em_promocao=pd.array(([True] * 3 + [False] * 12) * 13 + [False] * 5, dtype="boolean"))
    vendas.loc[vendas["em_promocao"].astype(bool), "quantidade"] = 20.0  # lift 2×
    planejada = pd.DataFrame({"sku": ["A"], "categoria": [None], "data_inicio": [HOJE], "data_fim": [HOJE + pd.Timedelta(days=9)], "descricao": ["Semana do cliente"]})
    sem = analisar_skus(vendas, _estoque(estoque_atual=150), _fornecedor(lead_time=10), hoje=HOJE).resumo.iloc[0]
    com = analisar_skus(vendas, _estoque(estoque_atual=150), _fornecedor(lead_time=10), hoje=HOJE,
                        promocoes_planejadas=planejada).resumo.iloc[0]
    assert sem["ponto_pedido"] == pytest.approx(100.0, rel=0.02)
    assert com["ponto_pedido"] == pytest.approx(200.0, rel=0.03)
    assert sem["quantidade_sugerida"] == 0  # 150 > 100: ainda não é hora
    assert com["quantidade_sugerida"] > 0  # com a promoção, 150 < 200: compra agora
    assert "promoção planejada 'Semana do cliente' +100%" in com["justificativa_previsao"]


def test_cobertura_usa_a_demanda_prevista_acumulada():
    vendas = _vendas("A", [10.0 + 0.2 * t for t in range(120)])
    resultado = analisar_skus(vendas, _estoque(estoque_atual=300), _fornecedor(), hoje=HOJE)
    linha = resultado.resumo.iloc[0]
    assert linha["cobertura_dias"] == pytest.approx(resultado.previsao.dias_ate_consumir(np.array([300.0]))[0])
    assert linha["cobertura_dias"] < 300 / linha["velocidade_media_movel"]
    assert linha["data_estimada_ruptura"] == HOJE + pd.Timedelta(days=linha["cobertura_dias"])


def test_estoque_de_seguranca_pelo_erro_medido_da_previsao():
    vendas = _vendas("A", list(np.random.default_rng(1).poisson(30, 120).astype(float)))
    resultado = analisar_skus(vendas, _estoque(estoque_minimo=pd.NA), _fornecedor(lead_time=16), hoje=HOJE)
    linha = resultado.resumo.iloc[0]
    detalhe = resultado.previsao.detalhes.iloc[0]
    assert linha["estoque_minimo_origem"] == "calculado_erro_previsao"
    z = Z_POR_CLASSE_ABC["A"]  # único SKU com faturamento = classe A
    sigma_lead_time = resultado.previsao.sigma_horizonte(16)[0]
    assert sigma_lead_time == pytest.approx(
        detalhe["sigma_erro_semanal"] * (16 / 7) ** detalhe["expoente_erro_horizonte"]
    )
    assert linha["estoque_minimo"] == math.ceil(z * sigma_lead_time)


def test_estoque_minimo_manual_continua_sendo_override():
    vendas = _vendas("A", list(np.random.default_rng(1).poisson(30, 120).astype(float)))
    linha = analisar_skus(vendas, _estoque(estoque_minimo=7), _fornecedor(), hoje=HOJE).resumo.iloc[0]
    assert linha["estoque_minimo"] == 7 and linha["estoque_minimo_origem"] == "manual"


def test_sem_erro_medido_volta_aos_metodos_da_fase_1():
    vendas = _vendas("A", [5.0] * 20)  # histórico curto: erro não medido
    linha = analisar_skus(vendas, _estoque(estoque_minimo=pd.NA), _fornecedor(), hoje=HOJE).resumo.iloc[0]
    assert linha["estoque_minimo_origem"] == "calculado_fallback_pico_demanda"


def test_falha_da_previsao_cai_para_media_movel_com_aviso(monkeypatch):
    def quebra(*args, **kwargs):
        raise RuntimeError("falha simulada")

    monkeypatch.setattr(analysis, "prever_demanda", quebra)
    vendas = _vendas("A", [10.0] * 60)
    resultado = analisar_skus(vendas, _estoque(), _fornecedor(), hoje=HOJE)
    assert resultado.metodo_demanda == "media_movel"
    assert resultado.previsao is None
    assert resultado.resumo.iloc[0]["fonte_velocidade"] == "media_movel"
    assert any("falha simulada" in a and "fallback" in a for a in resultado.avisos)


def test_metodo_invalido():
    with pytest.raises(ValueError, match="metodo"):
        analisar_skus(_vendas("A", [1.0]), _estoque(), _fornecedor(), hoje=HOJE, metodo="bola_de_cristal")


def test_resumo_tem_as_colunas_novas_e_confianca():
    resultado = analisar_skus(_vendas("A", [10.0] * 60), _estoque(), _fornecedor(), hoje=HOJE)
    assert list(resultado.resumo.columns) == COLUNAS_RESUMO_SKU
    linha = resultado.resumo.iloc[0]
    assert linha["confianca_previsao"] in {"alta", "media", "baixa"}
    assert linha["justificativa_previsao"].startswith("demanda base 10,0/dia")
    assert resultado.versao_metodo_previsao == "previsao-v1"
    assert resultado.premissas_previsao


def test_categoria_do_estoque_chega_na_previsao():
    resultado = analisar_skus(_vendas("A", [10.0] * 60), _estoque(categoria="Casa"), _fornecedor(), hoje=HOJE)
    assert resultado.resumo.iloc[0]["categoria"] == "Casa"


def test_estoque_vazio_continua_funcionando():
    vazio = _estoque().iloc[0:0]
    resultado = analisar_skus(_vendas("A", [1.0] * 5), vazio, _fornecedor(), hoje=HOJE)
    assert resultado.resumo.empty
    assert list(resultado.resumo.columns) == COLUNAS_RESUMO_SKU


def test_sku_sem_venda_nenhuma():
    estoque = pd.concat([_estoque("A"), _estoque("B", estoque_atual=40)], ignore_index=True)
    fornecedores = pd.concat([_fornecedor("A"), _fornecedor("B")], ignore_index=True)
    resultado = analisar_skus(_vendas("A", [10.0] * 60), estoque, fornecedores, hoje=HOJE)
    b = resultado.resumo.set_index("sku").loc["B"]
    assert b["velocidade_referencia"] == 0.0
    assert b["cobertura_dias"] is None or pd.isna(b["cobertura_dias"])
    assert b["urgencia"] == "Excesso"
    assert b["confianca_previsao"] == "baixa"


def test_previsao_minuscula_nao_estoura_a_data_de_ruptura():
    vendas = _vendas("A", [1.0] + [0.0] * 364)  # uma venda num ano
    linha = analisar_skus(vendas, _estoque(estoque_atual=500), _fornecedor(), hoje=HOJE).resumo.iloc[0]
    assert linha["cobertura_dias"] > 3650
    assert linha["data_estimada_ruptura"] is None or pd.isna(linha["data_estimada_ruptura"])
