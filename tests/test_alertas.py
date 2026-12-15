"""Item 9 (F): os quatro alertas chegam ao Sentry (falso, em memória).

Critério: "um alerta disparou num teste". Cada teste abaixo dispara um alerta
pelo caminho real (rota, middleware, webhook, verificação agendada) e confere
que o evento foi entregue ao SDK do Sentry."""

from __future__ import annotations

import sys
import types
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import index  # noqa: E402

import alertas  # noqa: E402
import registro  # noqa: E402
import rotas.conta as rota_conta  # noqa: E402

SEGREDO = "s" * 40
CRON = {"Authorization": f"Bearer {SEGREDO}"}


@pytest.fixture
def sentry(monkeypatch):
    enviados: list[tuple[str, str]] = []
    falso = types.ModuleType("sentry_sdk")
    falso.capture_message = lambda msg, level=None: enviados.append(("mensagem", msg))
    falso.capture_exception = lambda exc: enviados.append(("excecao", type(exc).__name__))
    monkeypatch.setitem(sys.modules, "sentry_sdk", falso)
    monkeypatch.setattr(registro, "_iniciar_sentry", lambda: True)
    monkeypatch.setenv("CRON_SECRET", SEGREDO)
    return enviados


def _cliente():
    return TestClient(index.app, raise_server_exceptions=False)


class _Banco:
    def __init__(self, resumo=None, erro=None):
        self.resumo, self.erro = resumo, erro

    def rpc(self, nome, _params):
        assert nome == "resumo_alertas"
        if self.erro:
            raise self.erro
        return SimpleNamespace(execute=lambda: SimpleNamespace(data=self.resumo))


def test_alerta_custo_de_ia_acima_de_10_por_cento_da_receita(sentry, monkeypatch, capsys):
    monkeypatch.setenv("ALFRED_CAMBIO_USD_BRL", "5.5")
    # 10 assinaturas Cabo = R$ 590; custo US$ 12 = R$ 66 (11,2%) -> alerta
    resumo = {"custo_ia_mes_usd": 12, "assinaturas_ativas": {"cabo": 10}, "fila_mais_antiga_seg": None}
    assert alertas.verificar(_Banco(resumo)) == {"alertas": ["alerta_custo_ia"]}
    assert ("mensagem", "alerta_custo_ia") in sentry
    assert '"fracao": 0.1119' in capsys.readouterr().out


def test_custo_de_ia_dentro_do_limite_nao_alerta(sentry):
    resumo = {"custo_ia_mes_usd": 10, "assinaturas_ativas": {"cabo": 10}, "fila_mais_antiga_seg": 30}
    assert alertas.verificar(_Banco(resumo)) == {"alertas": []}
    assert sentry == []


def test_custo_sem_receita_alerta(sentry):
    assert alertas.verificar(_Banco({"custo_ia_mes_usd": 0.5, "assinaturas_ativas": {}}))["alertas"] == [
        "alerta_custo_ia"
    ]


def test_alerta_fila_atrasada(sentry, monkeypatch):
    monkeypatch.setenv("ALFRED_ALERTA_FILA_MIN", "5")
    resumo = {"custo_ia_mes_usd": 0, "assinaturas_ativas": {}, "fila_mais_antiga_seg": 360, "fila_pendentes": 4}
    assert alertas.verificar(_Banco(resumo)) == {"alertas": ["alerta_fila_atrasada"]}
    assert ("mensagem", "alerta_fila_atrasada") in sentry


def test_verificacao_que_nao_le_os_numeros_tambem_alerta(sentry):
    assert alertas.verificar(_Banco(erro=ConnectionError("fora"))) == {"alertas": ["alerta_verificacao_falhou"]}
    assert ("excecao", "ConnectionError") in sentry


def test_rota_de_alertas_exige_cron_e_dispara(sentry, monkeypatch):
    monkeypatch.setattr(alertas, "verificar", lambda: {"alertas": ["alerta_fila_atrasada"]})
    assert _cliente().get("/api/interno/verificar-alertas").status_code == 401
    assert _cliente().get("/api/interno/verificar-alertas", headers=CRON).json() == {
        "alertas": ["alerta_fila_atrasada"]
    }


def test_alerta_de_5xx(sentry, monkeypatch):
    def quebra():
        raise RuntimeError("bug")

    monkeypatch.setattr(alertas, "verificar", quebra)
    r = _cliente().get("/api/interno/verificar-alertas", headers=CRON)
    assert r.status_code == 500
    assert ("excecao", "RuntimeError") in sentry


def test_alerta_de_falha_no_webhook(sentry, monkeypatch):
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", "whsec_teste_ficticio_0000")

    def quebra(*_a):
        raise ConnectionError("banco fora")

    monkeypatch.setattr(rota_conta, "processar_webhook", quebra)
    r = _cliente().post("/api/stripe/webhook", content=b"{}", headers={"stripe-signature": "t=1,v1=x"})
    assert r.status_code == 500
    assert ("excecao", "ConnectionError") in sentry
