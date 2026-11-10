"""
Assinatura paga do Alfred (Stripe Billing).

Fluxo:
1. O cliente logado clica em "Assinar" → `criar_checkout` abre o Checkout
   do Stripe (cartão; o Alfred nunca vê o número do cartão). A sessão leva
   `client_reference_id` e `metadata.tenant_id` = empresa do usuário.
2. O Stripe avisa o Alfred por webhook (`processar_webhook`). A assinatura
   do webhook é SEMPRE conferida com `STRIPE_WEBHOOK_SECRET` antes de ler
   qualquer coisa — um POST forjado é recusado. O estado da assinatura
   (ativa, em teste, inadimplente, cancelada) é gravado na tabela
   `assinaturas`, uma linha por empresa.
3. Toda rota paga do Alfred consulta `acesso_liberado(tenant_id)`: só
   `active` e `trialing` usam o produto. Inadimplente (`past_due`,
   `unpaid`), cancelada ou sem assinatura recebe 402 com o caminho para
   resolver (assinar ou atualizar o cartão no portal).
4. Cancelar, trocar o cartão, trocar de plano e baixar faturas/recibos é
   feito no Portal do Cliente do Stripe (`criar_portal`).

Sem `STRIPE_SECRET_KEY`/`STRIPE_PRICE_ID`/`STRIPE_WEBHOOK_SECRET`
(desenvolvimento local, testes) não há cobrança: tudo fica liberado. Em
produção o app se recusa a subir sem elas (ver api/index.py).
"""

from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone

from historico import HistoricoIndisponivel, _obter_client
from registro import registrar

TABELA = "assinaturas"
STATUS_COM_ACESSO = {"active", "trialing"}
_CACHE_SEGUNDOS = 30
_cache: dict[str, tuple[float, dict | None]] = {}


class AssinaturaIndisponivel(Exception):
    """Stripe ou banco não configurados/indisponíveis."""


class WebhookInvalido(Exception):
    """Webhook sem assinatura válida do Stripe (forjado ou corrompido)."""


def cobranca_configurada() -> bool:
    return all(os.environ.get(v) for v in ("STRIPE_SECRET_KEY", "STRIPE_PRICE_ID", "STRIPE_WEBHOOK_SECRET"))


def _stripe():
    import stripe  # import tardio: só quando a cobrança está configurada

    stripe.api_key = os.environ["STRIPE_SECRET_KEY"]
    return stripe


def _client_obrigatorio():
    client = _obter_client()
    if client is None:
        raise AssinaturaIndisponivel("Banco não configurado (SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY).")
    return client


def obter_assinatura(tenant_id: str) -> dict | None:
    agora = time.monotonic()
    em_cache = _cache.get(tenant_id)
    if em_cache and em_cache[0] > agora:
        return em_cache[1]
    resposta = _client_obrigatorio().table(TABELA).select("*").eq("tenant_id", tenant_id).execute()
    assinatura = (resposta.data or [None])[0]
    _cache[tenant_id] = (agora + _CACHE_SEGUNDOS, assinatura)
    return assinatura


def acesso_liberado(tenant_id: str) -> tuple[bool, str]:
    """(liberado, motivo). O motivo vai para a tela do cliente quando o
    acesso é negado — sempre dizendo o que fazer, nunca só "erro"."""
    if not cobranca_configurada():
        # Sem Stripe, só libera de propósito: no modo local (o próprio
        # computador) ou com ALFRED_ACESSO_SEM_COBRANCA=1 (ex.: piloto).
        # Antes liberava sempre — com login ligado e sem Stripe, qualquer
        # conta nova usava de graça (auditoria de 10/11/2026).
        from auth import modo_local_ativo

        if modo_local_ativo() or os.environ.get("ALFRED_ACESSO_SEM_COBRANCA") == "1":
            return True, "cobrança desligada neste ambiente"
        return False, "cobranca_indisponivel"
    assinatura = obter_assinatura(tenant_id)
    if not assinatura:
        return False, "sem_assinatura"
    status = assinatura.get("status")
    aceitos = {
        p.strip()
        for p in (os.environ.get("STRIPE_PRICE_IDS_ACEITOS") or os.environ.get("STRIPE_PRICE_ID") or "").split(",")
        if p.strip()
    }
    if aceitos and assinatura.get("price_id") and assinatura["price_id"] not in aceitos:
        # Assinatura de outro produto da mesma conta Stripe não libera o Alfred.
        return False, "plano_invalido"
    if status in STATUS_COM_ACESSO:
        return True, status
    if status in ("past_due", "unpaid", "incomplete"):
        return False, "pagamento_pendente"
    return False, "cancelada"


def resumo_publico(tenant_id: str) -> dict:
    """O que a tela de conta mostra sobre a assinatura."""
    if not cobranca_configurada():
        return {"cobranca": False}
    assinatura = obter_assinatura(tenant_id) or {}
    liberado, motivo = acesso_liberado(tenant_id)
    return {
        "cobranca": True,
        "liberado": liberado,
        "situacao": motivo,
        "status": assinatura.get("status"),
        "renova_em": assinatura.get("periodo_atual_fim"),
        "cancela_no_fim_do_periodo": bool(assinatura.get("cancelar_no_fim_do_periodo")),
        "tem_cliente_stripe": bool(assinatura.get("stripe_customer_id")),
    }


def criar_checkout(tenant_id: str, email: str | None, url_base: str) -> str:
    stripe = _stripe()
    existente = obter_assinatura(tenant_id) or {}
    parametros: dict = {
        "mode": "subscription",
        "line_items": [{"price": os.environ["STRIPE_PRICE_ID"], "quantity": 1}],
        "client_reference_id": tenant_id,
        "metadata": {"tenant_id": tenant_id},
        "subscription_data": {"metadata": {"tenant_id": tenant_id}},
        "success_url": f"{url_base}/app?assinatura=ok",
        "cancel_url": f"{url_base}/app?assinatura=cancelada",
        "allow_promotion_codes": True,
        "locale": "pt-BR",
    }
    dias_teste = int(os.environ.get("ALFRED_DIAS_TESTE_GRATIS", "0") or 0)
    if dias_teste > 0 and not existente:
        parametros["subscription_data"]["trial_period_days"] = dias_teste
    if existente.get("stripe_customer_id"):
        parametros["customer"] = existente["stripe_customer_id"]
    elif email:
        parametros["customer_email"] = email
    sessao = stripe.checkout.Session.create(**parametros)
    return sessao.url


def criar_portal(tenant_id: str, url_base: str) -> str:
    assinatura = obter_assinatura(tenant_id) or {}
    if not assinatura.get("stripe_customer_id"):
        raise AssinaturaIndisponivel("Esta conta ainda não tem assinatura para gerenciar.")
    stripe = _stripe()
    sessao = stripe.billing_portal.Session.create(
        customer=assinatura["stripe_customer_id"], return_url=f"{url_base}/app"
    )
    return sessao.url


def _iso(timestamp: int | None) -> str | None:
    if not timestamp:
        return None
    return datetime.fromtimestamp(int(timestamp), tz=timezone.utc).isoformat()


def _salvar_assinatura(
    assinatura_stripe: dict, tenant_id: str | None = None, evento_criado_em: int | None = None
) -> str | None:
    metadata = assinatura_stripe.get("metadata") or {}
    tenant_id = tenant_id or metadata.get("tenant_id")
    if not tenant_id:
        # Assinatura criada fora do Alfred (ex.: manualmente no painel do
        # Stripe) não tem empresa associada — ignorar é mais seguro do que
        # liberar acesso para alguém por adivinhação.
        registrar("aviso", "assinatura_sem_tenant_ignorada", assinatura=assinatura_stripe.get("id"))
        return None
    # Evento atrasado (o Stripe não garante ordem): se já aplicamos um evento
    # mais novo desta empresa, este é ignorado — um "updated" velho não
    # reativa uma assinatura cancelada (auditoria independente de 10/11/2026).
    if evento_criado_em:
        resposta = _client_obrigatorio().table(TABELA).select("*").eq("tenant_id", tenant_id).execute()
        atual = (resposta.data or [None])[0] or {}
        if int(atual.get("ultimo_evento_em") or 0) > int(evento_criado_em):
            registrar("aviso", "webhook_evento_antigo_ignorado", tenant=tenant_id, evento_em=evento_criado_em)
            return tenant_id
    itens = (assinatura_stripe.get("items") or {}).get("data") or [{}]
    item = itens[0]
    registro = {
        "tenant_id": tenant_id,
        "stripe_customer_id": assinatura_stripe.get("customer"),
        "stripe_subscription_id": assinatura_stripe.get("id"),
        "status": assinatura_stripe.get("status"),
        "price_id": (item.get("price") or {}).get("id"),
        "periodo_atual_fim": _iso(item.get("current_period_end") or assinatura_stripe.get("current_period_end")),
        "cancelar_no_fim_do_periodo": bool(assinatura_stripe.get("cancel_at_period_end")),
        "ultimo_evento_em": int(evento_criado_em) if evento_criado_em else None,
        "atualizado_em": datetime.now(timezone.utc).isoformat(),
    }
    _client_obrigatorio().table(TABELA).upsert(registro, on_conflict="tenant_id").execute()
    _cache.pop(tenant_id, None)
    return tenant_id


EVENTOS_DE_ASSINATURA = {
    "customer.subscription.created",
    "customer.subscription.updated",
    "customer.subscription.deleted",
    "customer.subscription.paused",
    "customer.subscription.resumed",
}


def _como_dict(objeto_stripe) -> dict:
    # StripeObject serializa como JSON; evita a API to_dict(), obsoleta.
    return objeto_stripe if isinstance(objeto_stripe, dict) else json.loads(str(objeto_stripe))


def _assinatura_da_fatura(fatura) -> str | None:
    # Versões novas da API do Stripe movem o id para parent.subscription_details.
    detalhes = (fatura.get("parent") or {}).get("subscription_details") or {}
    return fatura.get("subscription") or detalhes.get("subscription")


def processar_webhook(corpo: bytes, cabecalho_assinatura: str | None) -> str:
    """Confere a assinatura do webhook e atualiza a tabela `assinaturas`.
    Devolve o tipo do evento. Idempotente: reprocessar o mesmo evento grava
    o mesmo estado."""
    import stripe

    try:
        stripe.WebhookSignature.verify_header(
            corpo.decode("utf-8"),
            cabecalho_assinatura or "",
            os.environ["STRIPE_WEBHOOK_SECRET"],
            stripe.Webhook.DEFAULT_TOLERANCE,
        )
        # Só depois de conferida a assinatura o corpo é lido.
        evento = json.loads(corpo)
    except (ValueError, UnicodeDecodeError, stripe.SignatureVerificationError) as exc:
        raise WebhookInvalido("Assinatura do webhook inválida.") from exc

    tipo = evento["type"]
    objeto = evento["data"]["object"]
    if tipo in EVENTOS_DE_ASSINATURA:
        _salvar_assinatura(objeto, evento_criado_em=evento.get("created"))
    elif tipo == "checkout.session.completed" and objeto.get("subscription"):
        assinatura = _stripe().Subscription.retrieve(objeto["subscription"])
        _salvar_assinatura(_como_dict(assinatura), tenant_id=objeto.get("client_reference_id"))
    elif tipo in ("invoice.payment_failed", "invoice.paid") and _assinatura_da_fatura(objeto):
        # O status (past_due/active) também chega por customer.subscription.updated;
        # reler aqui garante o estado certo mesmo se os eventos chegarem fora de ordem.
        assinatura = _stripe().Subscription.retrieve(_assinatura_da_fatura(objeto))
        _salvar_assinatura(_como_dict(assinatura))
    return tipo


__all__ = [
    "AssinaturaIndisponivel",
    "HistoricoIndisponivel",
    "WebhookInvalido",
    "acesso_liberado",
    "cobranca_configurada",
    "criar_checkout",
    "criar_portal",
    "processar_webhook",
    "resumo_publico",
]
