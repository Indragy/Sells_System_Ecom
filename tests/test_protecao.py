"""Proteções gerais (src/protecao.py + src/registro.py): erro inesperado sem
detalhe interno, páginas 404/500, cabeçalhos de segurança e limite de
requisições."""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import index  # noqa: E402
import pytest
from fastapi.testclient import TestClient

import protecao  # noqa: E402
import rotas.chat as rotas_chat  # noqa: E402

NAVEGADOR = {"Accept": "text/html,application/xhtml+xml"}


@pytest.fixture(autouse=True)
def _sem_login(monkeypatch):
    for chave in ("SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY", "STRIPE_SECRET_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(chave, raising=False)


def _cliente():
    return TestClient(index.app, raise_server_exceptions=False)


def test_toda_resposta_tem_cabecalhos_de_seguranca_e_codigo_de_atendimento():
    resposta = _cliente().get("/api/health")
    for cabecalho in (
        "Strict-Transport-Security",
        "X-Content-Type-Options",
        "X-Frame-Options",
        "Referrer-Policy",
        "Permissions-Policy",
        "Content-Security-Policy",
    ):
        assert cabecalho in resposta.headers, cabecalho
    assert resposta.headers["X-Frame-Options"] == "DENY"
    assert "frame-ancestors 'none'" in resposta.headers["Content-Security-Policy"]
    assert len(resposta.headers["X-Request-Id"]) == 12


def test_csp_libera_o_supabase_configurado_e_nada_alem(monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "https://abc.supabase.co")
    csp = _cliente().get("/api/health").headers["Content-Security-Policy"]
    assert "connect-src 'self' https://abc.supabase.co" in csp
    assert "*" not in csp


def test_pagina_inexistente_no_navegador_mostra_404_do_alfred():
    resposta = _cliente().get("/nao-existe", headers=NAVEGADOR)
    assert resposta.status_code == 404
    assert "Página não encontrada" in resposta.text
    assert "Código de atendimento" in resposta.text


def test_rota_de_api_inexistente_responde_json():
    resposta = _cliente().get("/api/nao-existe")
    assert resposta.status_code == 404
    assert resposta.json()["codigo_atendimento"]


def test_erro_inesperado_nunca_mostra_detalhe_interno(monkeypatch, capsys):
    def explode():
        raise RuntimeError("senha-do-banco=segredo123 em /var/task/src/x.py")

    @index.app.get("/api/_teste_explode")
    def _rota():
        explode()

    try:
        resposta = _cliente().get("/api/_teste_explode")
        pagina = _cliente().get("/api/_teste_explode", headers=NAVEGADOR)
    finally:
        index.app.router.routes = [r for r in index.app.router.routes if getattr(r, "path", "") != "/api/_teste_explode"]
    assert resposta.status_code == 500
    assert "segredo123" not in resposta.text and "Traceback" not in resposta.text
    assert resposta.json()["codigo_atendimento"] == resposta.headers["X-Request-Id"]
    # O detalhe vai para o registro do servidor, achável pelo código.
    registros = [json.loads(l) for l in capsys.readouterr().out.splitlines() if l.startswith("{")]
    erro = [r for r in registros if r["evento"] == "erro_inesperado"][0]
    assert erro["requisicao"] == resposta.headers["X-Request-Id"]
    assert "segredo123" in erro["excecao"]
    assert "segredo123" not in pagina.text


def test_falha_da_ia_nao_mostra_a_excecao_ao_cliente(monkeypatch):
    import anthropic
    import httpx

    def ia_quebrada(*_a, **_k):
        raise anthropic.APIConnectionError(
            message="invalid x-api-key sk-ant-123", request=httpx.Request("POST", "https://api.anthropic.com")
        )

    monkeypatch.setattr(rotas_chat, "gerar_resposta_chat", ia_quebrada)
    resposta = _cliente().post("/api/chat", data={"message": "oi"})
    assert resposta.status_code == 502
    assert "inteligência artificial não respondeu" in resposta.json()["erro"]
    assert "sk-ant" not in resposta.text and "x-api-key" not in resposta.text


def test_erro_interno_do_alfred_nao_e_apresentado_como_falha_da_ia(monkeypatch):
    # 07/11/2026: um erro do próprio Alfred (data vazia no pacote) aparecia
    # como "a IA não respondeu" e escondia a causa real.
    def preparo_quebrado(*_a, **_k):
        raise TypeError("Object of type NaTType is not JSON serializable segredo123")

    monkeypatch.setattr(rotas_chat, "gerar_resposta_chat", preparo_quebrado)
    resposta = _cliente().post("/api/chat", data={"message": "oi"})
    assert resposta.status_code == 500
    assert "não é a IA" in resposta.json()["erro"]
    assert "segredo123" not in resposta.text and "NaTType" not in resposta.text


def test_recurso_indisponivel_nao_mostra_nome_de_variavel_interna():
    resposta = _cliente().get("/api/historico/mes_atual")
    assert resposta.status_code == 501
    assert "SUPABASE" not in resposta.text


def test_limite_de_requisicoes_nas_rotas_de_ia(monkeypatch):
    monkeypatch.setattr(protecao, "LIMITES", [("/api/chat", 3, 60), ("/api/", 120, 60)])
    cliente = _cliente()
    codigos = [cliente.post("/api/chat", data={"message": "oi"}).status_code for _ in range(4)]
    assert codigos[:3] == [200, 200, 200]
    assert codigos[3] == 429
    assert cliente.get("/api/health").status_code == 200  # outras rotas seguem livres


def test_muitas_sessoes_invalidas_seguidas_bloqueiam_o_ip(monkeypatch):
    import auth

    monkeypatch.setenv("SUPABASE_URL", "https://abc.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon")

    def recusa(_token):
        raise auth.NaoAutenticado("inválido")

    monkeypatch.setattr(auth, "_consultar_supabase", recusa)
    monkeypatch.setattr(protecao, "LIMITE_FALHAS_LOGIN", (5, 300))
    cliente = _cliente()
    codigos = [
        cliente.get("/api/historico", headers={"Authorization": f"Bearer chute-{i}"}).status_code for i in range(7)
    ]
    assert codigos[:5] == [401] * 5
    assert codigos[5:] == [429, 429]


def test_webhook_do_stripe_nunca_e_limitado(monkeypatch):
    monkeypatch.setattr(protecao, "LIMITES", [("/api/stripe/webhook", None, None), ("/api/", 1, 60)])
    cliente = _cliente()
    codigos = {cliente.post("/api/stripe/webhook", content=b"{}").status_code for _ in range(5)}
    assert codigos == {501}  # sem Stripe configurado: indisponível, nunca 429 nem 500


def test_falha_do_monitor_externo_fica_registrada_e_nao_derruba(monkeypatch, capsys):
    import types

    import registro

    falso = types.ModuleType("sentry_sdk")

    def quebra(*_a, **_k):
        raise RuntimeError("monitor fora do ar")

    falso.capture_message = quebra
    falso.capture_exception = quebra
    monkeypatch.setitem(sys.modules, "sentry_sdk", falso)
    monkeypatch.setattr(registro, "_iniciar_sentry", lambda: True)
    registro.registrar("erro", "algo_quebrou")
    saida = capsys.readouterr()
    assert "algo_quebrou" in saida.out
    assert "monitor_externo_falhou" in saida.err and "RuntimeError" in saida.err


def test_ip_do_limite_nao_vem_de_cabecalho_inventado_fora_de_proxy_confiavel(monkeypatch):
    # Auditoria independente de 10/11/2026: o 1º IP do X-Forwarded-For podia
    # ser inventado pelo cliente para fugir do limite de requisições.
    from types import SimpleNamespace

    def pedido(cabecalhos, host="10.0.0.5"):
        return SimpleNamespace(headers={k.lower(): v for k, v in cabecalhos.items()}, client=SimpleNamespace(host=host))

    monkeypatch.delenv("VERCEL", raising=False)
    monkeypatch.delenv("ALFRED_PROXY_CONFIAVEL", raising=False)
    assert protecao._ip(pedido({"X-Forwarded-For": "1.2.3.4"})) == "10.0.0.5"
    monkeypatch.setenv("VERCEL", "1")
    assert protecao._ip(pedido({"X-Real-IP": "8.8.8.8", "X-Forwarded-For": "1.2.3.4"})) == "8.8.8.8"
    monkeypatch.delenv("VERCEL")
    monkeypatch.setenv("ALFRED_PROXY_CONFIAVEL", "cloudflare")
    assert protecao._ip(pedido({"CF-Connecting-IP": "9.9.9.9", "X-Forwarded-For": "1.2.3.4"})) == "9.9.9.9"
