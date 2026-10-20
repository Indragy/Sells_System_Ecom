"""Teste de ponta a ponta para o endpoint /api/backtest (api/index.py)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import pytest
from fastapi.testclient import TestClient

from index import app  # noqa: E402

VENDAS_CSV_LINHAS = ["data,sku,canal,quantidade,preco_unitario"]
for _i in range(40):
    import datetime

    _dia = datetime.date(2026, 8, 1) + datetime.timedelta(days=_i)
    VENDAS_CSV_LINHAS.append(f"{_dia.strftime('%d/%m/%Y')},SKU001,Mercado Livre,10,50.00")
VENDAS_CSV = "\n".join(VENDAS_CSV_LINHAS) + "\n"

ESTOQUE_CSV = """sku,produto,estoque_atual,estoque_minimo,deposito
SKU001,Fone Bluetooth,0,0,Central
"""

FORNECEDORES_CSV = """sku,fornecedor,lead_time_dias,lead_time_maximo_dias,quantidade_minima_pedido,custo_unitario,ativo
SKU001,Fornecedor XPTO,2,2,1,30.00,true
"""


@pytest.fixture(autouse=True)
def _sem_acesso_restrito(monkeypatch):
    monkeypatch.delenv("APP_ACCESS_CODE", raising=False)
    monkeypatch.delenv("VERCEL_ENV", raising=False)


def _arquivos():
    return [
        ("files", ("vendas.csv", VENDAS_CSV, "text/csv")),
        ("files", ("estoque.csv", ESTOQUE_CSV, "text/csv")),
        ("files", ("fornecedores.csv", FORNECEDORES_CSV, "text/csv")),
    ]


def test_backtest_end_to_end_devolve_numero_e_premissas():
    client = TestClient(app)
    resposta = client.post("/api/backtest", data={"janela_dias": "5"}, files=_arquivos())

    assert resposta.status_code == 200
    corpo = resposta.json()
    backtest = corpo["backtest"]

    assert backtest["janela_dias"] == 5
    assert backtest["r_evitado_ruptura_reais"] == pytest.approx(200.0)
    assert backtest["dias_ruptura_evitados_total"] == 1
    assert len(backtest["premissas"]) > 0
    assert len(corpo["documents"]) == 1
    assert "Backtest" in corpo["documents"][0]["content"]


def test_backtest_sem_arquivos_devolve_400():
    client = TestClient(app)
    resposta = client.post("/api/backtest", data={})
    assert resposta.status_code == 400


def test_backtest_com_planilha_invalida_devolve_erro_sem_derrubar_o_servidor():
    client = TestClient(app)
    resposta = client.post(
        "/api/backtest",
        data={},
        files=[
            ("files", ("vendas.csv", "coluna_errada\n1\n", "text/csv")),
            ("files", ("estoque.csv", ESTOQUE_CSV, "text/csv")),
            ("files", ("fornecedores.csv", FORNECEDORES_CSV, "text/csv")),
        ],
    )
    assert resposta.status_code == 400
    assert "erro" in resposta.json()


def test_backtest_comparativo_end_to_end_devolve_baseline_x_novo():
    client = TestClient(app)
    resposta = client.post(
        "/api/backtest-comparativo", data={"janela_dias": "30", "passo_dias": "5"}, files=_arquivos()
    )

    assert resposta.status_code == 200
    corpo = resposta.json()
    comparativo = corpo["backtest_comparativo"]

    assert comparativo["janela_dias"] == 30
    assert comparativo["passo_dias"] == 5
    assert comparativo["metodo_vencedor"] in {"novo", "baseline", "empate"}
    assert len(comparativo["por_sku"]) == 1
    assert comparativo["por_sku"][0]["sku"] == "SKU001"
    assert len(comparativo["premissas"]) > 0
    assert len(corpo["documents"]) == 1
    assert "Backtest Comparativo" in corpo["documents"][0]["content"]


def test_backtest_comparativo_sem_arquivos_devolve_400():
    client = TestClient(app)
    resposta = client.post("/api/backtest-comparativo", data={})
    assert resposta.status_code == 400


def test_exportar_xlsx_backtest_comparativo():
    client = TestClient(app)
    resposta_backtest = client.post(
        "/api/backtest-comparativo", data={"janela_dias": "30", "passo_dias": "5"}, files=_arquivos()
    )
    comparativo = resposta_backtest.json()["backtest_comparativo"]

    resposta = client.post(
        "/api/exportar",
        json={"formato": "xlsx", "tipo": "backtest_comparativo", "analysis_context": comparativo},
    )
    assert resposta.status_code == 200
    assert resposta.headers["content-type"].startswith("application/vnd.openxmlformats")
