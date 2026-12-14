"""Assinatura paga (src/assinatura.py + rotas em api/index.py).

Os webhooks são assinados exatamente como o Stripe assina
(`t=<timestamp>,v1=<HMAC-SHA256 do "timestamp.corpo" com o segredo>`), e
conferidos pela própria biblioteca oficial `stripe` — nada de atalho que
só exista no teste. Banco e login são substituídos por falsos em memória.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import index  # noqa: E402
import pytest
from fastapi.testclient import TestClient

import assinatura  # noqa: E402
import auth  # noqa: E402

SEGREDO = "whsec_teste_segredo"
TOKENS = {"token-a": "empresa-a", "token-b": "empresa-b"}


class _Consulta:
    def __init__(self, banco, nome):
        self.banco, self.nome, self.filtros, self.modo = banco, nome, [], "select"

    def select(self, *_a, **_k):
        return self

    def eq(self, campo, valor):
        self.filtros.append((campo, valor))
        return self

    def upsert(self, registro, on_conflict):
        self.modo, self.registro, self.chave = "upsert", registro, on_conflict
        return self

    def insert(self, registro):
        self.modo, self.registro = "insert", registro
        return self

    def execute(self):
        linhas = self.banco.setdefault(self.nome, [])
        if self.modo == "insert":  # como o Postgres: chave repetida é erro
            if any(l.get("id") == self.registro.get("id") for l in linhas):
                raise RuntimeError("duplicate key value violates unique constraint")
            linhas.append(dict(self.registro))
            return type("R", (), {"data": [self.registro]})()
        if self.modo == "upsert":
            linhas[:] = [l for l in linhas if l[self.chave] != self.registro[self.chave]] + [dict(self.registro)]
            return type("R", (), {"data": [self.registro]})()
        dados = [l for l in linhas if all(l.get(c) == v for c, v in self.filtros)]
        return type("R", (), {"data": dados})()


class _Banco:
    def __init__(self):
        self.tabelas: dict = {}

    def table(self, nome):
        return _Consulta(self.tabelas, nome)


@pytest.fixture
def banco(monkeypatch):
    banco = _Banco()
    monkeypatch.setenv("SUPABASE_URL", "https://exemplo.supabase.co")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon")
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_x")
    monkeypatch.setenv("STRIPE_PRICE_ID", "price_mensal")
    monkeypatch.setenv("STRIPE_WEBHOOK_SECRET", SEGREDO)
    monkeypatch.delenv("ALFRED_DIAS_TESTE_GRATIS", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setattr(assinatura, "_obter_client", lambda: banco)

    def supabase_falso(token):
        if token not in TOKENS:
            raise auth.NaoAutenticado("inválido")
        return {"id": TOKENS[token], "email": f"{TOKENS[token]}@exemplo.com"}

    monkeypatch.setattr(auth, "_consultar_supabase", supabase_falso)
    auth._cache.clear()
    assinatura._cache.clear()
    return banco


def _cliente():
    return TestClient(index.app, raise_server_exceptions=False)


def _assinar(corpo: bytes, segredo: str = SEGREDO, ts: int | None = None) -> str:
    ts = ts or int(time.time())
    assinatura_hmac = hmac.new(segredo.encode(), f"{ts}.".encode() + corpo, hashlib.sha256).hexdigest()
    return f"t={ts},v1={assinatura_hmac}"


def _evento_assinatura(tipo: str, status: str, tenant: str | None = "empresa-a", id_evento: str = "evt_1") -> bytes:
    metadata = {"tenant_id": tenant} if tenant else {}
    return json.dumps(
        {
            "id": id_evento,
            "object": "event",
            "type": tipo,
            "data": {
                "object": {
                    "id": "sub_123",
                    "object": "subscription",
                    "customer": "cus_123",
                    "status": status,
                    "cancel_at_period_end": False,
                    "metadata": metadata,
                    "items": {"data": [{"price": {"id": "price_mensal"}, "current_period_end": 1798761600}]},
                }
            },
        }
    ).encode()


def _enviar_webhook(corpo: bytes, assinatura_cabecalho: str | None):
    cabecalhos = {"stripe-signature": assinatura_cabecalho} if assinatura_cabecalho else {}
    return _cliente().post("/api/stripe/webhook", content=corpo, headers=cabecalhos)


A = {"Authorization": "Bearer token-a"}
B = {"Authorization": "Bearer token-b"}


# --- Webhook: só aceita o que o Stripe assinou ------------------------------


def test_webhook_sem_assinatura_e_recusado_e_nao_libera_nada(banco):
    resposta = _enviar_webhook(_evento_assinatura("customer.subscription.created", "active"), None)
    assert resposta.status_code == 400
    assert banco.tabelas.get("assinaturas", []) == []


def test_webhook_assinado_com_outro_segredo_e_recusado(banco):
    corpo = _evento_assinatura("customer.subscription.created", "active")
    resposta = _enviar_webhook(corpo, _assinar(corpo, segredo="whsec_de_um_atacante"))
    assert resposta.status_code == 400
    assert banco.tabelas.get("assinaturas", []) == []


def test_webhook_com_corpo_adulterado_depois_de_assinado_e_recusado(banco):
    corpo = _evento_assinatura("customer.subscription.created", "past_due")
    cabecalho = _assinar(corpo)
    adulterado = corpo.replace(b"past_due", b"active\x20\x20")
    assert _enviar_webhook(adulterado, cabecalho).status_code == 400


def test_webhook_antigo_reenviado_fora_da_janela_e_recusado(banco):
    corpo = _evento_assinatura("customer.subscription.created", "active")
    uma_hora_atras = int(time.time()) - 3600
    assert _enviar_webhook(corpo, _assinar(corpo, ts=uma_hora_atras)).status_code == 400


def test_webhook_valido_grava_a_assinatura_da_empresa(banco):
    corpo = _evento_assinatura("customer.subscription.created", "active")
    resposta = _enviar_webhook(corpo, _assinar(corpo))
    assert resposta.status_code == 200
    [linha] = banco.tabelas["assinaturas"]
    assert linha["tenant_id"] == "empresa-a"
    assert linha["status"] == "active"
    assert linha["stripe_customer_id"] == "cus_123"
    assert linha["periodo_atual_fim"].startswith("2027-01-01")


def test_mesmo_webhook_duas_vezes_e_idempotente(banco):
    corpo = _evento_assinatura("customer.subscription.updated", "active")
    _enviar_webhook(corpo, _assinar(corpo))
    _enviar_webhook(corpo, _assinar(corpo))
    assert len(banco.tabelas["assinaturas"]) == 1


def test_assinatura_sem_empresa_associada_e_ignorada(banco):
    corpo = _evento_assinatura("customer.subscription.created", "active", tenant=None)
    assert _enviar_webhook(corpo, _assinar(corpo)).status_code == 200
    assert banco.tabelas.get("assinaturas", []) == []


# --- Paywall: sem pagamento, nenhuma rota paga responde ---------------------

ROTAS_PAGAS = [
    ("post", "/api/chat", {"data": {"message": "oi"}}),
    ("post", "/api/backtest", {"files": [("files", ("a.csv", b"x", "text/csv"))]}),
    ("post", "/api/backtest-comparativo", {"files": [("files", ("a.csv", b"x", "text/csv"))]}),
    ("post", "/api/exportar", {"json": {"formato": "csv", "analysis_context": {"skus": []}}}),
    ("get", "/api/historico", {}),
    ("get", "/api/historico/mes_atual", {}),
    ("get", "/api/dashboard", {}),
    ("post", "/api/decisoes", {"json": {"decisoes": []}}),
    ("post", "/api/decisoes/resultado", {"files": [("files", ("a.csv", b"x", "text/csv"))]}),
    ("get", "/api/decisoes/painel", {}),
]


@pytest.mark.parametrize("metodo, rota, kwargs", ROTAS_PAGAS)
def test_logado_sem_assinatura_recebe_402_em_toda_rota_paga(banco, metodo, rota, kwargs):
    resposta = getattr(_cliente(), metodo)(rota, headers=A, **kwargs)
    assert resposta.status_code == 402, (rota, resposta.text)
    assert resposta.json()["detail"]["codigo"] == "sem_assinatura"


@pytest.mark.parametrize(
    "status, codigo",
    [("past_due", "pagamento_pendente"), ("unpaid", "pagamento_pendente"), ("canceled", "cancelada"),
     ("incomplete_expired", "cancelada"), ("paused", "cancelada")],
)
def test_inadimplente_ou_cancelado_e_bloqueado_com_o_motivo_certo(banco, status, codigo):
    corpo = _evento_assinatura("customer.subscription.updated", status)
    _enviar_webhook(corpo, _assinar(corpo))
    resposta = _cliente().get("/api/historico", headers=A)
    assert resposta.status_code == 402
    assert resposta.json()["detail"]["codigo"] == codigo


@pytest.mark.parametrize("status", ["active", "trialing"])
def test_assinatura_ativa_ou_em_teste_gratis_libera(banco, status):
    corpo = _evento_assinatura("customer.subscription.created", status)
    _enviar_webhook(corpo, _assinar(corpo))
    assert _cliente().get("/api/historico", headers=A).status_code == 200


def test_assinatura_de_uma_empresa_nunca_libera_outra(banco):
    corpo = _evento_assinatura("customer.subscription.created", "active", tenant="empresa-a")
    _enviar_webhook(corpo, _assinar(corpo))
    assert _cliente().get("/api/historico", headers=A).status_code == 200
    assert _cliente().get("/api/historico", headers=B).status_code == 402


def test_cancelamento_bloqueia_na_hora_seguinte_ao_webhook(banco):
    criado = _evento_assinatura("customer.subscription.created", "active", id_evento="evt_1")
    _enviar_webhook(criado, _assinar(criado))
    assert _cliente().get("/api/historico", headers=A).status_code == 200
    cancelado = _evento_assinatura("customer.subscription.deleted", "canceled", id_evento="evt_2")
    _enviar_webhook(cancelado, _assinar(cancelado))
    assert _cliente().get("/api/historico", headers=A).status_code == 402


def test_sem_conseguir_conferir_o_pagamento_nunca_libera(banco, monkeypatch):
    def banco_fora(_tenant):
        raise assinatura.AssinaturaIndisponivel("timeout")

    monkeypatch.setattr(assinatura, "obter_assinatura", banco_fora)
    assert _cliente().get("/api/historico", headers=A).status_code == 503


def test_fatura_recusada_marca_como_inadimplente(banco, monkeypatch):
    import stripe

    class _AssinaturaStripe:
        def __str__(self):  # como o StripeObject de verdade: JSON
            return json.dumps(json.loads(_evento_assinatura("x", "past_due"))["data"]["object"])

    monkeypatch.setattr(stripe.Subscription, "retrieve", staticmethod(lambda _id: _AssinaturaStripe()))
    corpo = json.dumps(
        {"id": "evt_f", "object": "event", "type": "invoice.payment_failed",
         "data": {"object": {"id": "in_1", "object": "invoice", "parent": {"subscription_details": {"subscription": "sub_123"}}}}}
    ).encode()
    assert _enviar_webhook(corpo, _assinar(corpo)).status_code == 200
    assert banco.tabelas["assinaturas"][0]["status"] == "past_due"
    assert _cliente().get("/api/historico", headers=A).json()["detail"]["codigo"] == "pagamento_pendente"


# --- Checkout e portal -------------------------------------------------------


def test_checkout_leva_a_empresa_e_o_plano_certos(banco, monkeypatch):
    import stripe

    capturado = {}

    def criar(**parametros):
        capturado.update(parametros)
        return type("Sessao", (), {"url": "https://checkout.stripe.com/c/teste"})()

    monkeypatch.setattr(stripe.checkout.Session, "create", staticmethod(criar))
    monkeypatch.setenv("ALFRED_DIAS_TESTE_GRATIS", "14")
    resposta = _cliente().post("/api/assinatura/checkout", headers=A)
    assert resposta.status_code == 200
    assert resposta.json()["url"] == "https://checkout.stripe.com/c/teste"
    assert capturado["client_reference_id"] == "empresa-a"
    assert capturado["subscription_data"]["metadata"] == {"tenant_id": "empresa-a"}
    assert capturado["subscription_data"]["trial_period_days"] == 14
    assert capturado["line_items"] == [{"price": "price_mensal", "quantity": 1}]
    assert capturado["customer_email"] == "empresa-a@exemplo.com"


def test_quem_ja_assinou_nao_ganha_teste_gratis_de_novo(banco, monkeypatch):
    import stripe

    corpo = _evento_assinatura("customer.subscription.deleted", "canceled")
    _enviar_webhook(corpo, _assinar(corpo))
    capturado = {}
    monkeypatch.setattr(
        stripe.checkout.Session, "create",
        staticmethod(lambda **p: capturado.update(p) or type("S", (), {"url": "u"})()),
    )
    monkeypatch.setenv("ALFRED_DIAS_TESTE_GRATIS", "14")
    _cliente().post("/api/assinatura/checkout", headers=A)
    assert "trial_period_days" not in capturado["subscription_data"]
    assert capturado["customer"] == "cus_123"


def test_checkout_exige_login(banco):
    assert _cliente().post("/api/assinatura/checkout").status_code == 401


def test_portal_sem_assinatura_explica_e_nao_quebra(banco):
    resposta = _cliente().post("/api/assinatura/portal", headers=A)
    assert resposta.status_code == 400


def test_portal_abre_para_o_cliente_stripe_da_propria_empresa(banco, monkeypatch):
    import stripe

    corpo = _evento_assinatura("customer.subscription.created", "active")
    _enviar_webhook(corpo, _assinar(corpo))
    capturado = {}
    monkeypatch.setattr(
        stripe.billing_portal.Session, "create",
        staticmethod(lambda **p: capturado.update(p) or type("S", (), {"url": "https://billing.stripe.com/p/x"})()),
    )
    resposta = _cliente().post("/api/assinatura/portal", headers=A)
    assert resposta.json()["url"] == "https://billing.stripe.com/p/x"
    assert capturado["customer"] == "cus_123"


def test_resumo_da_assinatura_para_a_tela_de_conta(banco):
    corpo = _evento_assinatura("customer.subscription.created", "trialing")
    _enviar_webhook(corpo, _assinar(corpo))
    resumo = _cliente().get("/api/assinatura", headers=A).json()
    assert resumo["liberado"] is True
    assert resumo["status"] == "trialing"
    assert resumo["tem_cliente_stripe"] is True


# --- Auditoria independente de 10/11/2026 (P2) --------------------------------


def _evento_com_data(tipo, status, criado, price="price_mensal"):
    evento = json.loads(_evento_assinatura(tipo, status, id_evento=f"evt_{tipo}_{criado}"))
    evento["created"] = criado
    evento["data"]["object"]["items"]["data"][0]["price"]["id"] = price
    return json.dumps(evento).encode()


def test_evento_atrasado_nao_reativa_assinatura_cancelada(banco):
    cancelado = _evento_com_data("customer.subscription.deleted", "canceled", criado=2000)
    assert _enviar_webhook(cancelado, _assinar(cancelado)).status_code == 200
    atrasado = _evento_com_data("customer.subscription.updated", "active", criado=1000)
    assert _enviar_webhook(atrasado, _assinar(atrasado)).status_code == 200
    assinatura._cache.clear()
    assert assinatura.acesso_liberado("empresa-a") == (False, "cancelada")


def test_assinatura_de_outro_plano_nao_libera_acesso(banco):
    outro = _evento_com_data("customer.subscription.created", "active", criado=1000, price="price_de_outro_produto")
    assert _enviar_webhook(outro, _assinar(outro)).status_code == 200
    assinatura._cache.clear()
    assert assinatura.acesso_liberado("empresa-a") == (False, "plano_invalido")


# --- Teto de IA por plano (price_id da assinatura) --------------------------


def test_teto_de_ia_vem_do_plano_e_reserva_acima_do_teto_e_negada(banco, monkeypatch):
    import cota_ia

    cota_ia.limpar()
    corpo = _evento_assinatura("customer.subscription.created", "active")
    assert _enviar_webhook(corpo, _assinar(corpo)).status_code == 200
    monkeypatch.setenv("ALFRED_TETO_IA_POR_PRICE", '{"price_mensal": 0.05, "price_pro": 1.0}')
    monkeypatch.setenv("ALFRED_RESERVA_IA_USD", "0.10")
    assert cota_ia.teto_diario_usd("empresa-a") == 0.05  # plano da assinatura
    assert cota_ia.teto_diario_usd("empresa-sem-plano") == 2.0  # sem plano: teto padrão
    assert cota_ia.reservar("empresa-a", 0.10) is False  # acima do teto do plano: negado
    assert cota_ia.gasto_hoje("empresa-a") == 0  # a reserva negada não conta gasto
    # /api/report (relatório legado que chamava a IA) foi removido no item 0.
    assert _cliente().get("/api/report", headers=A).status_code in (404, 405)


# --- Item 4 (G3): eventos, plano no banco, carência e reconciliação ----------


def test_webhook_repetido_nao_reaplica_e_fica_registrado_uma_vez(banco):
    ativo = _evento_com_data("customer.subscription.updated", "active", criado=1000)
    assert _enviar_webhook(ativo, _assinar(ativo)).status_code == 200
    # Uma pessoa muda o banco à mão (ou outro evento já mudou): o reenvio do
    # MESMO evento não pode desfazer isso.
    banco.tabelas["assinaturas"][0]["status"] = "canceled"
    assert _enviar_webhook(ativo, _assinar(ativo)).status_code == 200
    assert banco.tabelas["assinaturas"][0]["status"] == "canceled"
    assert [e["id"] for e in banco.tabelas["eventos_stripe"]] == ["evt_customer.subscription.updated_1000"]


def test_plano_vem_do_banco_gravado_pelo_webhook(banco, monkeypatch):
    import orcamento_ia

    monkeypatch.setenv("ALFRED_PLANO_POR_PRICE", json.dumps({"price_mensal": "essencial", "price_pro": "pro"}))
    corpo = _evento_com_data("customer.subscription.created", "active", criado=1000)
    _enviar_webhook(corpo, _assinar(corpo))
    assert banco.tabelas["assinaturas"][0]["plano"] == "essencial"
    assert orcamento_ia.plano_da_conta("empresa-a") == "essencial"
    assert orcamento_ia.plano_da_conta("empresa-b") == "recruta"  # sem assinatura


def test_price_desconhecido_vira_recruta(banco, monkeypatch):
    monkeypatch.setenv("ALFRED_PLANO_POR_PRICE", "{}")
    corpo = _evento_com_data("customer.subscription.created", "active", criado=1000)
    _enviar_webhook(corpo, _assinar(corpo))
    assert assinatura.plano_efetivo("empresa-a") == "recruta"


def test_inadimplente_bloqueado_na_hora_e_rebaixado_para_recruta_depois_de_5_dias(banco, monkeypatch):
    import time as _time

    import orcamento_ia

    monkeypatch.setenv("ALFRED_PLANO_POR_PRICE", json.dumps({"price_mensal": "essencial"}))
    agora = int(_time.time())
    ativo = _evento_com_data("customer.subscription.created", "active", criado=agora - 100)
    _enviar_webhook(ativo, _assinar(ativo))
    assert _cliente().get("/api/historico", headers=A).status_code == 200

    inicio = _time.perf_counter()
    atrasado = _evento_com_data("customer.subscription.updated", "past_due", criado=agora - 50)
    _enviar_webhook(atrasado, _assinar(atrasado))
    r = _cliente().get("/api/historico", headers=A)
    assert r.status_code == 402 and r.json()["detail"]["codigo"] == "pagamento_pendente"
    assert _time.perf_counter() - inicio < 60  # bloqueado em menos de 1 minuto
    assert orcamento_ia.plano_da_conta("empresa-a") == "recruta"

    # Novo evento de inadimplência não reinicia a carência.
    de_novo = _evento_com_data("customer.subscription.updated", "unpaid", criado=agora - 10)
    _enviar_webhook(de_novo, _assinar(de_novo))
    linha = banco.tabelas["assinaturas"][0]
    assert linha["inadimplente_desde"].startswith(_time.strftime("%Y-%m-%d", _time.gmtime(agora - 50)))

    # 6 dias depois: rebaixada para o Recruta, sem apagar nada.
    linha["inadimplente_desde"] = "2020-01-01T00:00:00+00:00"
    assinatura._cache.clear()
    assert assinatura.acesso_liberado("empresa-a") == (True, "rebaixada_recruta")
    assert orcamento_ia.plano_da_conta("empresa-a") == "recruta"
    assert linha["stripe_subscription_id"] == "sub_123"  # dados mantidos

    # Pagou: volta ao plano e zera a inadimplência.
    pago = _evento_com_data("customer.subscription.updated", "active", criado=agora)
    _enviar_webhook(pago, _assinar(pago))
    assert banco.tabelas["assinaturas"][0]["inadimplente_desde"] is None
    assert orcamento_ia.plano_da_conta("empresa-a") == "essencial"


def test_reconciliacao_corrige_divergencia_e_relata(banco, monkeypatch):
    import stripe

    corpo = _evento_com_data("customer.subscription.created", "active", criado=1000)
    _enviar_webhook(corpo, _assinar(corpo))

    class _Sub:
        def __init__(self, status):
            self.status = status

        def __str__(self):
            objeto = json.loads(_evento_assinatura("x", self.status))["data"]["object"]
            return json.dumps(objeto)

    estado = {"status": "active"}
    monkeypatch.setattr(stripe.Subscription, "retrieve", staticmethod(lambda _id: _Sub(estado["status"])))
    limpo = assinatura.reconciliar()
    assert limpo == {"conferidas": 1, "corrigidas": 0, "divergencias": [], "falhas": []}

    estado["status"] = "canceled"  # um webhook se perdeu
    resumo = assinatura.reconciliar()
    assert resumo["corrigidas"] == 1 and resumo["divergencias"][0]["stripe"][0] == "canceled"
    assert banco.tabelas["assinaturas"][0]["status"] == "canceled"
    assert assinatura.reconciliar()["corrigidas"] == 0  # depois de corrigir, limpa


def test_rota_de_reconciliacao_exige_o_segredo(banco, monkeypatch):
    monkeypatch.delenv("CRON_SECRET", raising=False)
    assert _cliente().get("/api/interno/reconciliar-assinaturas").status_code == 401  # sem segredo: fechado
    monkeypatch.setenv("CRON_SECRET", "s" * 40)
    assert _cliente().get("/api/interno/reconciliar-assinaturas", headers={"Authorization": "Bearer errado"}).status_code == 401
    monkeypatch.setattr(assinatura, "reconciliar", lambda: {"conferidas": 0})
    import rotas.conta as rota_conta

    monkeypatch.setattr(rota_conta, "reconciliar", lambda: {"conferidas": 0})
    r = _cliente().get("/api/interno/reconciliar-assinaturas", headers={"Authorization": "Bearer " + "s" * 40})
    assert r.status_code == 200 and r.json() == {"conferidas": 0}
