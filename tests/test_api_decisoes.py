"""Endpoints de decisões do comprador e a ferramenta registrar_decisoes do
chat — de ponta a ponta, inclusive com o banco indisponível."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import pytest
from fastapi.testclient import TestClient

import decisoes  # noqa: E402
from ai_report import _executar_ferramenta_chat, payload_para_ia  # noqa: E402
from index import app  # noqa: E402
from tests.test_decisoes import _ClienteFalso, _payload  # noqa: E402

VENDAS = "data,sku,canal,quantidade,preco_unitario\n" + "".join(
    f"2026-08-{d:02d},SKU001,Shopee,10,50.0\n2026-08-{d:02d},SKU002,Shopee,4,30.0\n" for d in range(1, 29)
)
ESTOQUE = "sku,produto,estoque_atual,estoque_minimo,deposito\nSKU001,Fone,5,5,C\nSKU002,Cabo,3,2,C\n"
FORNECEDORES = (
    "sku,fornecedor,lead_time_dias,quantidade_minima_pedido,custo_unitario,ativo\n"
    "SKU001,Forn A,10,1,20.0,True\nSKU002,Forn B,7,1,10.0,True\n"
)


@pytest.fixture(autouse=True)
def _ambiente(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    monkeypatch.delenv("APP_ACCESS_CODE", raising=False)


@pytest.fixture
def cliente():
    return TestClient(app)


@pytest.fixture
def contexto(cliente):
    """Análise real via /api/chat (o mesmo caminho do navegador)."""
    resposta = cliente.post(
        "/api/chat",
        data={"message": "analise e sugira compras"},
        files=[("files", ("vendas.csv", VENDAS, "text/csv")), ("files", ("estoque.csv", ESTOQUE, "text/csv")),
               ("files", ("fornecedores.csv", FORNECEDORES, "text/csv"))],
    )
    contexto = resposta.json()["analysis_context"]
    assert contexto["analise_id"]
    assert sum(1 for s in contexto["skus"] if s["quantidade_sugerida"] > 0) == 2
    return contexto


def test_ponta_a_ponta_com_banco_gravando(cliente, contexto, monkeypatch):
    banco = _ClienteFalso()
    monkeypatch.setattr(decisoes, "_obter_client", lambda: banco)
    resposta = cliente.post("/api/decisoes", json={
        "analysis_context": contexto,
        "usuario": "navegador-1",
        "itens": [{"sku": "*", "decisao": "aceitou"},
                  {"sku": "SKU002", "decisao": "ajustou", "quantidade_final": 1, "motivos": ["orcamento"]}],
    })
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo == {"registrados": 2, "pendentes": [], "aviso": None}
    gravados = {r["sku"]: r for r in banco.upserts[0][1]}
    assert gravados["SKU001"]["decisao"] == "aceitou"
    assert gravados["SKU002"]["quantidade_final"] == 1
    assert gravados["SKU001"]["analise_id"] == contexto["analise_id"]
    assert gravados["SKU001"]["contexto"]["previsao_periodo"] is not None  # snapshot da previsão
    assert gravados["SKU001"]["decidido_por"].startswith("u_")


def test_banco_indisponivel_devolve_pendentes_e_o_reenvio_grava_depois(cliente, contexto, monkeypatch):
    # 1) Banco fora do ar: análise segue, decisões voltam como pendentes.
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClienteFalso(falhar=ConnectionError("pausado")))
    resposta = cliente.post("/api/decisoes", json={"analysis_context": contexto, "itens": [{"sku": "*", "decisao": "aceitou"}]})
    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["registrados"] == 0 and len(corpo["pendentes"]) == 2
    assert "Nada foi perdido" in corpo["aviso"]

    # 2) Banco volta: a fila do navegador é reenviada e gravada.
    banco = _ClienteFalso()
    monkeypatch.setattr(decisoes, "_obter_client", lambda: banco)
    reenvio = cliente.post("/api/decisoes/reenviar", json={"registros": corpo["pendentes"]})
    assert reenvio.status_code == 200
    assert reenvio.json()["registrados"] == 2 and reenvio.json()["pendentes"] == []
    assert {r["sku"] for r in banco.upserts[0][1]} == {"SKU001", "SKU002"}


def test_sem_supabase_configurado_tambem_vira_pendencia(cliente, contexto):
    resposta = cliente.post("/api/decisoes", json={"analysis_context": contexto, "itens": [{"sku": "SKU001", "decisao": "adiou"}]})
    assert resposta.status_code == 200
    assert len(resposta.json()["pendentes"]) == 1


def test_decisao_invalida_e_400_com_motivo(cliente, contexto):
    resposta = cliente.post("/api/decisoes", json={"analysis_context": contexto,
                                                    "itens": [{"sku": "SKU001", "decisao": "recusou"}]})
    assert resposta.status_code == 400
    assert "motivo" in resposta.json()["erro"]
    assert cliente.post("/api/decisoes", json={"itens": []}).status_code == 400
    assert cliente.post("/api/decisoes/reenviar", json={"registros": []}).status_code == 400
    assert cliente.post("/api/decisoes/reenviar", json={"registros": [{"sku": "A", "decisao": "x"}]}).status_code == 400


def test_endpoints_exigem_codigo_de_acesso(cliente, contexto, monkeypatch):
    monkeypatch.setenv("APP_ACCESS_CODE", "segredo")
    assert cliente.post("/api/decisoes", json={"analysis_context": contexto, "itens": []}).status_code == 401
    assert cliente.post("/api/decisoes/reenviar", json={"registros": [{}]}).status_code == 401


# ---------------------------------------------------------------------------
# Ferramenta do chat
# ---------------------------------------------------------------------------


def test_ferramenta_do_chat_registra_e_marca_no_contexto(monkeypatch):
    banco = _ClienteFalso()
    monkeypatch.setattr(decisoes, "_obter_client", lambda: banco)
    payload = _payload() | {"_usuario_decisor": "nav-9"}
    texto, novo = _executar_ferramenta_chat(
        "registrar_decisoes",
        {"itens": [{"sku": "*", "decisao": "aceitou"},
                   {"sku": "A", "decisao": "ajustou", "quantidade_final": 60, "motivos": ["preco"]}]},
        payload,
    )
    resumo = json.loads(texto)
    assert resumo["registradas_no_banco"] == 2 and resumo["guardadas_para_reenvio"] == 0
    assert novo["decisoes_registradas"]["A"] == {"decisao": "ajustou", "quantidade_final": 60}
    assert novo["decisoes_pendentes"] == []
    assert "decisoes_registradas" not in payload  # o original não é alterado
    assert banco.upserts[0][1][0]["decidido_por"].startswith("u_")


def test_ferramenta_do_chat_com_banco_fora_guarda_no_contexto(monkeypatch):
    monkeypatch.setattr(decisoes, "_obter_client", lambda: None)
    texto, novo = _executar_ferramenta_chat("registrar_decisoes", {"itens": [{"sku": "*", "decisao": "aceitou"}]}, _payload())
    assert json.loads(texto)["guardadas_para_reenvio"] == 2
    assert len(novo["decisoes_pendentes"]) == 2


def test_ferramenta_do_chat_recusa_item_invalido_sem_gravar(monkeypatch):
    banco = _ClienteFalso()
    monkeypatch.setattr(decisoes, "_obter_client", lambda: banco)
    texto, novo = _executar_ferramenta_chat("registrar_decisoes", {"itens": [{"sku": "A", "decisao": "recusou"}]}, _payload())
    assert texto.startswith("Não registrei") and "motivo" in texto
    assert banco.upserts == []


def test_ia_nao_recebe_chaves_internas_nem_a_fila():
    payload = _payload() | {"_usuario_decisor": "nav-9", "decisoes_pendentes": [{"sku": "A"}]}
    enxuto = payload_para_ia(payload)
    assert "_usuario_decisor" not in enxuto and "decisoes_pendentes" not in enxuto
