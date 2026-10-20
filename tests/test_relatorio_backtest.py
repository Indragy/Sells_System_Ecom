"""Relatório do backtest comparativo (HTML/XLSX/CSV) e o endpoint
/api/backtest/comparar."""
from __future__ import annotations

import io
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

from fastapi.testclient import TestClient  # noqa: E402

from backtest import comparar_metodos  # noqa: E402
from calendario_comercial import interpretar_calendario  # noqa: E402
from dados_sinteticos import BLACK_FRIDAY, gerar_historico_sintetico  # noqa: E402
from relatorio_backtest import gerar_csv, gerar_html, gerar_xlsx, tabela_resumo  # noqa: E402


@pytest.fixture(scope="module")
def resultado():
    d = gerar_historico_sintetico(n_skus_por_categoria=4, hoje=pd.Timestamp("2026-12-31"), seed=3)
    return comparar_metodos(d.vendas, d.estoque, d.fornecedores, d.hoje, n_origens=4, demanda=d.demanda,
                            calendario=interpretar_calendario({"datas": [BLACK_FRIDAY]}))


def test_html_tem_veredito_resumo_categorias_piorou_e_premissas(resultado):
    pagina = gerar_html(resultado)
    assert pagina.startswith("<!doctype html>")
    assert ("APROVADA" in pagina) == resultado.aprovado
    for trecho in ("<h2>Resumo</h2>", "<h2>Por categoria</h2>", "<h2>Onde a previsão piorou</h2>",
                   "<h2>Premissas</h2>", "CUSTO TOTAL (decide a aprovação)", "prefers-color-scheme:dark"):
        assert trecho in pagina
    for premissa in resultado.premissas[:3]:
        assert premissa.split(" ")[0] in pagina


def test_html_lista_os_skus_que_pioraram(resultado):
    pagina = gerar_html(resultado)
    piorou = resultado.por_sku[resultado.por_sku["piorou"]]
    for sku in piorou["sku"]:
        assert f"<td>{sku}</td>" in pagina
    if piorou.empty:
        assert "Em nenhum SKU a previsão teve custo total maior" in pagina


def test_html_reprovado_quando_nao_supera_o_baseline(resultado):
    import copy

    reprovado = copy.copy(resultado)
    reprovado.aprovado = False
    assert "REPROVADA" in gerar_html(reprovado)


def test_tabela_resumo_diferenca_e_baseline_menos_previsao(resultado):
    t = tabela_resumo(resultado).set_index("metrica")
    linha = t.loc["CUSTO TOTAL (decide a aprovação)"]
    assert linha["diferenca_a_favor_da_previsao"] == pytest.approx(linha["baseline"] - linha["previsao"])
    assert linha["diferenca_a_favor_da_previsao"] == pytest.approx(resultado.total["ganho_total_reais"])


def test_xlsx_tem_as_abas_e_o_veredito(resultado):
    abas = pd.read_excel(io.BytesIO(gerar_xlsx(resultado)), sheet_name=None)
    assert list(abas) == ["Resumo", "Por categoria", "Por SKU", "Piorou", "Premissas"]
    assert abas["Resumo"].iloc[0]["previsao"] == ("APROVADA" if resultado.aprovado else "REPROVADA")
    assert len(abas["Por SKU"]) == len(resultado.por_sku)
    assert len(abas["Piorou"]) == int(resultado.por_sku["piorou"].sum())
    assert len(abas["Premissas"]) == len(resultado.premissas)


def test_csv_por_sku(resultado):
    df = pd.read_csv(io.BytesIO(gerar_csv(resultado)), encoding="utf-8-sig")
    assert len(df) == len(resultado.por_sku)
    assert {"wape_baseline", "wape_previsao", "ganho_total_reais", "piorou"} <= set(df.columns)


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------


@pytest.fixture
def cliente(monkeypatch, tmp_path):
    monkeypatch.delenv("APP_ACCESS_CODE", raising=False)
    monkeypatch.delenv("VERCEL_ENV", raising=False)
    from index import app

    return TestClient(app)


def _uploads():
    d = gerar_historico_sintetico(n_skus_por_categoria=2, hoje=pd.Timestamp("2026-10-01"), seed=5, dias=300)
    vendas = d.vendas.assign(data=d.vendas["data"].dt.strftime("%Y-%m-%d"))
    return [
        ("files", ("vendas.csv", vendas.to_csv(index=False), "text/csv")),
        ("files", ("estoque.csv", d.estoque.to_csv(index=False), "text/csv")),
        ("files", ("fornecedores.csv", d.fornecedores.to_csv(index=False), "text/csv")),
    ]


def test_endpoint_json_traz_veredito_premissas_e_piorou(cliente):
    resposta = cliente.post("/api/backtest/comparar", data={"n_origens": "3"}, files=_uploads())
    assert resposta.status_code == 200, resposta.text
    corpo = resposta.json()
    assert isinstance(corpo["aprovado"], bool)
    assert len(corpo["origens"]) == 3
    assert corpo["premissas"]
    assert "skus_em_que_piorou" in corpo
    assert {"wape_baseline", "wape_previsao", "ganho_total_reais"} <= set(corpo["total"])


@pytest.mark.parametrize("formato, tipo", [("html", "text/html"), ("xlsx", "spreadsheetml"), ("csv", "text/csv")])
def test_endpoint_arquivos(cliente, formato, tipo):
    resposta = cliente.post("/api/backtest/comparar", data={"n_origens": "2", "formato": formato}, files=_uploads())
    assert resposta.status_code == 200
    assert tipo in resposta.headers["content-type"]
    assert f"backtest_comparativo.{formato}" in resposta.headers["content-disposition"]


def test_endpoint_valida_parametros(cliente):
    assert cliente.post("/api/backtest/comparar", data={"formato": "pdf"}, files=_uploads()).status_code == 400
    assert cliente.post("/api/backtest/comparar", data={"n_origens": "0"}, files=_uploads()).status_code == 400
