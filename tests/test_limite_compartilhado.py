"""Item 16: limite de requisições fora da memória (Upstash/Redis via REST),
para valer entre todas as instâncias do servidor."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import index  # noqa: E402

import protecao  # noqa: E402


class RedisFalso:
    """Imita o endpoint /pipeline do Upstash (INCR, EXPIRE, GET)."""

    def __init__(self):
        self.dados: dict[str, int] = {}
        self.expira: dict[str, int] = {}
        self.chamadas = 0

    def __call__(self, comandos):
        self.chamadas += 1
        saida = []
        for cmd, chave, *resto in comandos:
            if cmd == "INCR":
                self.dados[chave] = self.dados.get(chave, 0) + 1
                saida.append({"result": self.dados[chave]})
            elif cmd == "EXPIRE":
                self.expira[chave] = int(resto[0])
                saida.append({"result": 1})
            elif cmd == "GET":
                v = self.dados.get(chave)
                saida.append({"result": None if v is None else str(v)})
        return saida


@pytest.fixture(autouse=True)
def _limpo(monkeypatch):
    for chave in ("SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY", "STRIPE_SECRET_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(chave, raising=False)
    protecao.limpar_limites()
    yield
    protecao.limpar_limites()


def _com_redis(monkeypatch, redis):
    monkeypatch.setenv("UPSTASH_REDIS_REST_URL", "https://exemplo.upstash.io")
    monkeypatch.setenv("UPSTASH_REDIS_REST_TOKEN", "token-de-teste")
    monkeypatch.setattr(protecao, "_enviar_upstash", lambda url, token, comandos: redis(comandos))


def test_com_redis_configurado_o_limite_e_contado_no_redis(monkeypatch):
    redis = RedisFalso()
    _com_redis(monkeypatch, redis)
    monkeypatch.setattr(protecao, "LIMITES", [("/api/", 2, 60)])
    cliente = TestClient(index.app, raise_server_exceptions=False)
    codigos = [cliente.get("/api/health").status_code for _ in range(3)]
    assert codigos == [200, 200, 429]
    assert any(k.startswith("alfred:limite:/api/:") for k in redis.dados)
    assert all(v == 60 for v in redis.expira.values())
    assert not protecao._janelas  # nada na memória da instância


def test_outra_instancia_enxerga_a_mesma_contagem(monkeypatch):
    redis = RedisFalso()
    _com_redis(monkeypatch, redis)
    monkeypatch.setattr(protecao, "LIMITES", [("/api/", 2, 60)])
    cliente = TestClient(index.app, raise_server_exceptions=False)
    cliente.get("/api/health")
    cliente.get("/api/health")
    protecao.limpar_limites()  # "outra instância": memória vazia, mesmo Redis
    assert cliente.get("/api/health").status_code == 429


def test_redis_fora_do_ar_cai_para_a_memoria_sem_derrubar(monkeypatch):
    def quebrado(url, token, comandos):
        raise OSError("sem rede")

    monkeypatch.setenv("UPSTASH_REDIS_REST_URL", "https://exemplo.upstash.io")
    monkeypatch.setenv("UPSTASH_REDIS_REST_TOKEN", "token-de-teste")
    monkeypatch.setattr(protecao, "_enviar_upstash", quebrado)
    monkeypatch.setattr(protecao, "LIMITES", [("/api/", 2, 60)])
    cliente = TestClient(index.app, raise_server_exceptions=False)
    codigos = [cliente.get("/api/health").status_code for _ in range(3)]
    assert codigos == [200, 200, 429]


def test_falhas_de_login_tambem_vao_para_o_redis(monkeypatch):
    redis = RedisFalso()
    _com_redis(monkeypatch, redis)
    monkeypatch.setattr(protecao, "LIMITE_FALHAS_LOGIN", (2, 300))
    monkeypatch.setenv("SUPABASE_URL", "https://exemplo.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon")
    import auth

    def recusa(_token):
        raise auth.NaoAutenticado("inválido")

    monkeypatch.setattr(auth, "_consultar_supabase", recusa)
    cliente = TestClient(index.app, raise_server_exceptions=False)
    for _ in range(2):
        cliente.post("/api/chat", data={"message": "oi"}, headers={"Authorization": "Bearer invalido"})
    assert any(k.startswith("alfred:falhas:") for k in redis.dados)
    protecao.limpar_limites()
    assert cliente.get("/api/health").status_code == 429
