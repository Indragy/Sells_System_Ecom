"""Login (Supabase Auth) e isolamento por empresa na API (api/index.py +
src/auth.py). O Supabase Auth é substituído por um falso em memória: cada
token válido corresponde a um usuário; qualquer outro é recusado, como o
`GET /auth/v1/user` de verdade faria."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import index  # noqa: E402
import pytest
from fastapi.testclient import TestClient

import auth  # noqa: E402
import rotas.historico as rotas_historico  # noqa: E402

USUARIOS = {
    "token-da-empresa-a": {"id": "uuid-empresa-a", "email": "compras@empresa-a.com"},
    "token-da-empresa-b": {"id": "uuid-empresa-b", "email": "compras@empresa-b.com"},
}


def _supabase_falso(token: str) -> dict:
    if token not in USUARIOS:
        raise auth.NaoAutenticado("Sessão expirada ou inválida. Entre novamente.")
    return USUARIOS[token]


@pytest.fixture(autouse=True)
def _login_ligado(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://exemplo.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon-publica")
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(auth, "_consultar_supabase", _supabase_falso)
    auth._cache.clear()


def _cliente():
    return TestClient(index.app, raise_server_exceptions=False)


ROTAS_PROTEGIDAS = [
    ("post", "/api/chat", {"data": {"message": "oi"}}),
    ("post", "/api/backtest", {"files": [("files", ("a.csv", b"x", "text/csv"))]}),
    ("post", "/api/backtest-comparativo", {"files": [("files", ("a.csv", b"x", "text/csv"))]}),
    ("post", "/api/exportar", {"json": {"formato": "csv", "analysis_context": {"skus": []}}}),
    ("get", "/api/report", {}),
    ("get", "/api/historico", {}),
    ("get", "/api/historico/mes_atual", {}),
    ("get", "/api/dashboard", {}),
    ("post", "/api/decisoes", {"json": {"decisoes": []}}),
    ("post", "/api/decisoes/resultado", {"files": [("files", ("a.csv", b"x", "text/csv"))]}),
    ("get", "/api/decisoes/painel", {}),
]


@pytest.mark.parametrize("metodo, rota, kwargs", ROTAS_PROTEGIDAS)
def test_toda_rota_de_dados_exige_login(metodo, rota, kwargs):
    resposta = getattr(_cliente(), metodo)(rota, **kwargs)
    assert resposta.status_code == 401, (rota, resposta.text)


@pytest.mark.parametrize("metodo, rota, kwargs", ROTAS_PROTEGIDAS)
def test_token_forjado_ou_expirado_e_recusado(metodo, rota, kwargs):
    resposta = getattr(_cliente(), metodo)(rota, headers={"Authorization": "Bearer token-inventado"}, **kwargs)
    assert resposta.status_code == 401, (rota, resposta.text)


def test_cabecalho_sem_bearer_e_recusado():
    resposta = _cliente().get("/api/historico", headers={"Authorization": "token-da-empresa-a"})
    assert resposta.status_code == 401


def test_codigo_de_acesso_antigo_nao_abre_mais_nada():
    resposta = _cliente().get("/api/historico", headers={"X-Access-Code": "qualquer"})
    assert resposta.status_code == 401


def test_usuario_logado_acessa():
    resposta = _cliente().get("/api/historico", headers={"Authorization": "Bearer token-da-empresa-a"})
    assert resposta.status_code == 200


def test_config_publica_nunca_expoe_a_service_role(monkeypatch):
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "service-role-secreta")
    corpo = _cliente().get("/api/config").json()
    assert corpo == {
        "auth": True,
        "supabase_url": "https://exemplo.supabase.co",
        "supabase_anon_key": "anon-publica",
    }
    assert "service-role-secreta" not in str(corpo)


def test_cada_empresa_so_grava_e_le_os_proprios_dados(monkeypatch):
    # O banco é substituído por um falso que registra o tenant de cada acesso.
    gravado: dict = {}
    vistos: list[str] = []

    def painel(*, tenant_id):
        vistos.append(tenant_id)
        return {"total_decisoes": len(gravado.get(tenant_id, []))}

    from decisoes import ResultadoRegistroDecisoes

    monkeypatch.setattr(
        rotas_historico,
        "registrar_decisoes",
        lambda decisoes, *, tenant_id: (
            gravado.setdefault(tenant_id, []).extend(decisoes)
            or ResultadoRegistroDecisoes(linhas_recebidas=len(decisoes), linhas_gravadas=len(decisoes))
        ),
    )
    monkeypatch.setattr(rotas_historico, "obter_painel_aprendizado", painel)

    decisao = {"analise_id": "a1", "sku": "SKU_X", "decisao": "aceitou", "tenant_id": "uuid-empresa-b"}
    resposta = _cliente().post(
        "/api/decisoes", json={"decisoes": [decisao]}, headers={"Authorization": "Bearer token-da-empresa-a"}
    )
    assert resposta.status_code == 200, resposta.text
    assert list(gravado) == ["uuid-empresa-a"]  # o tenant enviado no corpo é ignorado

    painel_b = _cliente().get("/api/decisoes/painel", headers={"Authorization": "Bearer token-da-empresa-b"}).json()
    assert vistos == ["uuid-empresa-b"]
    assert painel_b["total_decisoes"] == 0


def test_servico_de_login_fora_do_ar_vira_503_e_nunca_libera_acesso(monkeypatch):
    def fora_do_ar(_token):
        raise auth.AuthIndisponivel("timeout")

    monkeypatch.setattr(auth, "_consultar_supabase", fora_do_ar)
    resposta = _cliente().get("/api/historico", headers={"Authorization": "Bearer token-da-empresa-a"})
    assert resposta.status_code == 503


def test_logout_esquece_o_token_imediatamente():
    cabecalho = {"Authorization": "Bearer token-da-empresa-a"}
    assert _cliente().get("/api/historico", headers=cabecalho).status_code == 200
    assert auth._cache  # validação ficou em cache
    _cliente().post("/api/logout", headers=cabecalho)
    assert not auth._cache


def test_paginas_e_script_de_login_sao_publicos():
    cliente = _cliente()
    assert cliente.get("/").status_code == 200
    assert cliente.get("/dashboard").status_code == 200
    resposta = cliente.get("/auth.js")
    assert resposta.status_code == 200
    assert "AlfredAuth" in resposta.text
