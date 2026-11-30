"""Etapa 4: a tela /ferramentas é servida, o chat tem o seletor de modo e a
rota /api/chat aceita e devolve o modo ativo."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import pytest
from fastapi.testclient import TestClient
from index import app


@pytest.fixture(autouse=True)
def _sem_ia(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("APP_ACCESS_CODE", raising=False)


def test_pagina_de_ferramentas_tem_as_quatro_abas_e_os_estados():
    r = TestClient(app).get("/ferramentas")
    assert r.status_code == 200
    html = r.text
    for aba in ("aba-cotacao", "aba-lucro", "aba-mercado", "aba-parametros"):
        assert f'id="{aba}"' in html
    # estados de carregamento, vazio e erro, e nada de innerHTML com dado do servidor
    assert "carregando" in html and "estado erro" in html
    assert ".innerHTML" not in html


def test_chat_tem_seletor_de_modo_e_envia_o_modo():
    html = TestClient(app).get("/app").text
    assert 'id="modoAlfred"' in html and "modo_alfred" in html and 'href="/ferramentas"' in html


@pytest.mark.parametrize(("pedido", "esperado"), [("lucro_maximo", "lucro_maximo"), ("inventado", "economico")])
def test_api_chat_devolve_o_modo_ativo(pedido, esperado):
    r = TestClient(app).post("/api/chat", data={"message": "oi", "modo_alfred": pedido})
    assert r.status_code == 200
    assert r.json()["modo_alfred"] == esperado
