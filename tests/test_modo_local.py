"""Brecha de login (auditoria de 10/11/2026, achado 1): sem login
configurado, só existe o modo local ligado de propósito, e ele só atende o
próprio computador."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import index  # noqa: E402

import auth  # noqa: E402


@pytest.fixture(autouse=True)
def _sem_login(monkeypatch):
    for chave in ("SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY", "STRIPE_SECRET_KEY"):
        monkeypatch.delenv(chave, raising=False)


def test_sem_login_e_sem_modo_local_nenhuma_requisicao_vira_usuario_de_teste(monkeypatch):
    monkeypatch.delenv("ALFRED_MODO_LOCAL", raising=False)
    with pytest.raises(auth.AuthIndisponivel):
        auth.obter_usuario(None)
    r = TestClient(index.app, raise_server_exceptions=False).post("/api/conta/excluir", json={"confirmacao": "EXCLUIR"})
    assert r.status_code == 503


def test_modo_local_recusa_pedido_que_veio_de_fora_do_computador(monkeypatch):
    monkeypatch.setenv("ALFRED_MODO_LOCAL", "1")
    cliente = TestClient(index.app, raise_server_exceptions=False)
    assert cliente.get("/api/historico").status_code != 403
    por_proxy = cliente.get("/api/historico", headers={"X-Forwarded-For": "203.0.113.9"})
    assert por_proxy.status_code == 403
    outra_maquina = TestClient(index.app, raise_server_exceptions=False, client=("192.168.0.20", 5000))
    assert outra_maquina.post("/api/conta/excluir", json={"confirmacao": "EXCLUIR"}).status_code == 403


def test_com_login_configurado_o_modo_local_nao_libera_nada(monkeypatch):
    monkeypatch.setenv("ALFRED_MODO_LOCAL", "1")
    monkeypatch.setenv("SUPABASE_URL", "https://x.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon")
    with pytest.raises(auth.NaoAutenticado):
        auth.obter_usuario(None)


def test_login_ligado_sem_cobranca_nao_libera_acesso_de_graca(monkeypatch):
    import assinatura

    monkeypatch.delenv("ALFRED_MODO_LOCAL", raising=False)
    monkeypatch.delenv("ALFRED_ACESSO_SEM_COBRANCA", raising=False)
    monkeypatch.setenv("SUPABASE_URL", "https://x.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon")
    liberado, motivo = assinatura.acesso_liberado("empresa-1")
    assert not liberado and motivo == "cobranca_indisponivel"
    monkeypatch.setenv("ALFRED_ACESSO_SEM_COBRANCA", "1")
    assert assinatura.acesso_liberado("empresa-1")[0]


def test_modo_local_sem_cobranca_continua_liberado(monkeypatch):
    import assinatura

    monkeypatch.setenv("ALFRED_MODO_LOCAL", "1")
    assert assinatura.acesso_liberado("default")[0]
