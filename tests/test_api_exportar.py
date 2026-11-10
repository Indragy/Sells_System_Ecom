"""Teste de ponta a ponta para o endpoint /api/exportar (api/index.py)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import pytest
from fastapi.testclient import TestClient
from index import app  # noqa: E402

from contexto_assinado import assinar  # noqa: E402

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
# Modo local: a empresa é "default". A análise precisa vir assinada pelo servidor.
_PAYLOAD = assinar(_PAYLOAD, "default")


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


def test_exportar_pdf_e_remontado_pelo_servidor_a_partir_da_analise_assinada():
    from tests.test_validador_ia import _payload_real

    client = TestClient(app)
    payload = assinar(_payload_real(), "default")
    resposta = client.post(
        "/api/exportar",
        json={"formato": "pdf", "documento": {"name": "plano_de_compras.md", "content": "# FORJADO"},
              "analysis_context": payload},
    )
    assert resposta.status_code == 200
    assert resposta.headers["content-type"] == "application/pdf"
    assert resposta.content.startswith(b"%PDF")


def test_exportar_com_analise_alterada_no_navegador_e_recusado():
    client = TestClient(app)
    adulterado = dict(_PAYLOAD, skus=[dict(_PAYLOAD["skus"][0], quantidade_sugerida=99999)])
    assert client.post("/api/exportar", json={"formato": "csv", "analysis_context": adulterado}).status_code == 400
    sem_analise = {"formato": "pdf", "documento": {"name": "plano.md", "content": "# Forjado"}}
    assert client.post("/api/exportar", json=sem_analise).status_code == 400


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
        {"formato": "xlsx", "analysis_context": assinar({"skus": "nao-e-lista"}, "default")},
        {"formato": "csv", "analysis_context": "nao-e-objeto"},
        {"formato": "xlsx", "analysis_context": assinar({"skus": [{"sku": "A"}], "financeiro": "lixo"}, "default")},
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


def test_exportar_pdf_nome_com_caracteres_de_cabecalho_e_recusado_sem_injetar_cabecalho():
    # Só os nomes dos documentos da análise são aceitos — nada vindo do
    # navegador chega ao cabeçalho Content-Disposition.
    client = TestClient(app)
    resposta = client.post(
        "/api/exportar",
        json={"formato": "pdf", "documento": {"name": 'rel"\r\nX-Injetado: 1.md'}, "analysis_context": _PAYLOAD},
    )
    assert resposta.status_code == 400
    assert "X-Injetado" not in resposta.headers
