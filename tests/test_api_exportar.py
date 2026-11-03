"""Teste de ponta a ponta para o endpoint /api/exportar (api/index.py)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import pytest
from fastapi.testclient import TestClient

from index import app  # noqa: E402

_PAYLOAD = {
    "skus": [
        {
            "sku": "SKU001", "produto": "Fone", "urgencia": "Crítico", "quantidade_sugerida": 10,
            "custo_estimado_compra": 500.0, "fornecedor_recomendado": "F1", "cobertura_dias": 2.0,
            "lead_time_dias": 5, "estoque_atual": 3, "valor_em_estoque_reais": 30.0, "valor_em_excesso_reais": 0.0,
        }
    ],
    "financeiro": {"capital_total_imobilizado_reais": 30.0},
}


@pytest.fixture(autouse=True)
def _sem_acesso_restrito(monkeypatch):
    monkeypatch.delenv("APP_ACCESS_CODE", raising=False)
    monkeypatch.delenv("VERCEL_ENV", raising=False)


def test_exportar_csv():
    client = TestClient(app)
    resposta = client.post("/api/exportar", json={"formato": "csv", "analysis_context": _PAYLOAD})
    assert resposta.status_code == 200
    assert resposta.headers["content-type"].startswith("text/csv")
    assert b"SKU001" in resposta.content


def test_exportar_xlsx():
    client = TestClient(app)
    resposta = client.post("/api/exportar", json={"formato": "xlsx", "analysis_context": _PAYLOAD})
    assert resposta.status_code == 200
    assert "spreadsheetml" in resposta.headers["content-type"]


def test_exportar_pdf():
    client = TestClient(app)
    resposta = client.post(
        "/api/exportar",
        json={"formato": "pdf", "documento": {"name": "plano.md", "content": "# Plano\n\nTeste."}},
    )
    assert resposta.status_code == 200
    assert resposta.headers["content-type"] == "application/pdf"
    assert resposta.content.startswith(b"%PDF")


def test_exportar_formato_invalido_devolve_400():
    client = TestClient(app)
    resposta = client.post("/api/exportar", json={"formato": "docx", "analysis_context": _PAYLOAD})
    assert resposta.status_code == 400


def test_exportar_pdf_sem_conteudo_devolve_400():
    client = TestClient(app)
    resposta = client.post("/api/exportar", json={"formato": "pdf", "documento": {"name": "plano.md"}})
    assert resposta.status_code == 400


def test_exportar_xlsx_sem_analysis_context_devolve_400():
    client = TestClient(app)
    resposta = client.post("/api/exportar", json={"formato": "xlsx"})
    assert resposta.status_code == 400


@pytest.mark.parametrize(
    "corpo",
    [
        {"formato": "xlsx", "analysis_context": {"skus": "nao-e-lista"}},
        {"formato": "csv", "analysis_context": "nao-e-objeto"},
        {"formato": "xlsx", "analysis_context": {"skus": [{"sku": "A"}], "financeiro": "lixo"}},
        {"formato": "pdf", "documento": "nao-e-objeto"},
        {"formato": "pdf", "documento": {"name": "x", "content": 123}},
    ],
)
def test_exportar_payload_malformado_vira_400_e_nunca_500(corpo):
    # O corpo vem do navegador (pode estar adulterado ou ser de uma versão
    # antiga do app): dado inválido é erro do pedido (400), nunca do servidor.
    client = TestClient(app, raise_server_exceptions=False)
    resposta = client.post("/api/exportar", json=corpo)
    assert resposta.status_code == 400
    assert "Traceback" not in resposta.text


def test_exportar_pdf_nome_com_caracteres_de_cabecalho_e_sanitizado():
    client = TestClient(app)
    resposta = client.post(
        "/api/exportar",
        json={"formato": "pdf", "documento": {"name": 'rel"\r\nX-Injetado: 1.md', "content": "# Título\n\ntexto"}},
    )
    assert resposta.status_code == 200
    assert "X-Injetado" not in resposta.headers
    assert '"' not in resposta.headers["content-disposition"].split("filename=")[1].strip('"')
