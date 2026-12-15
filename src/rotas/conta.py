"""Conta do cliente (exportar/excluir dados, LGPD) e assinatura (Stripe)."""

from __future__ import annotations

import hmac
import os

from fastapi import APIRouter, Body, Header, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response

import alertas
import retencao
from assinatura import (
    AssinaturaIndisponivel,
    WebhookInvalido,
    criar_checkout,
    criar_portal,
    processar_webhook,
    reconciliar,
    resumo_publico,
)
from auth import (
    esquecer_token,
)
from conta import (
    excluir_conta,
    exportar_dados,
)
from historico import (
    HistoricoIndisponivel,
)
from registro import registrar
from rotas.comum import (
    _indisponivel,
    _url_publica,
    _usuario_autenticado,
)

router = APIRouter()


@router.get("/api/conta/exportar")
def conta_exportar(authorization: str | None = Header(default=None)) -> Response:
    """Portabilidade/acesso (LGPD art. 18): todos os dados da empresa do
    usuário num JSON. Só exige login — não depende de assinatura ativa."""
    usuario = _usuario_autenticado(authorization)
    try:
        conteudo = exportar_dados(usuario)
    except HistoricoIndisponivel as exc:
        raise _indisponivel(exc) from exc
    return Response(
        content=conteudo,
        media_type="application/json",
        headers={"Content-Disposition": 'attachment; filename="alfred-meus-dados.json"'},
    )


@router.post("/api/conta/excluir")
def conta_excluir(corpo: dict = Body(default={}), authorization: str | None = Header(default=None)) -> dict:
    """Eliminação (LGPD art. 18): apaga todos os dados da empresa, cancela a
    assinatura e remove o login. Exige {"confirmacao": "EXCLUIR"}."""
    usuario = _usuario_autenticado(authorization)
    if (corpo or {}).get("confirmacao") != "EXCLUIR":
        raise HTTPException(status_code=400, detail='Para excluir a conta, envie {"confirmacao": "EXCLUIR"}.')
    try:
        resultado = excluir_conta(usuario)
    except HistoricoIndisponivel as exc:
        raise _indisponivel(exc) from exc
    except Exception as exc:
        registrar("erro", "excluir_conta_falhou", excecao=exc, usuario=usuario.id)
        raise HTTPException(
            status_code=503, detail="Não consegui concluir a exclusão agora. Nada foi cobrado; tente de novo."
        ) from exc
    esquecer_token(authorization)
    return resultado


@router.get("/api/assinatura")
def assinatura_atual(authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_autenticado(authorization)
    try:
        return resumo_publico(usuario.tenant_id)
    except (AssinaturaIndisponivel, HistoricoIndisponivel) as exc:
        raise HTTPException(status_code=503, detail="Não consegui consultar sua assinatura agora.") from exc


@router.post("/api/assinatura/checkout")
def assinatura_checkout(request: Request, authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_autenticado(authorization)
    try:
        return {"url": criar_checkout(usuario.tenant_id, usuario.email, _url_publica(request))}
    except Exception as exc:
        registrar("erro", "checkout_falhou", excecao=exc, usuario=usuario.id)
        raise HTTPException(status_code=503, detail="Não consegui abrir o pagamento agora. Tente de novo.") from exc


@router.post("/api/assinatura/portal")
def assinatura_portal(request: Request, authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_autenticado(authorization)
    try:
        return {"url": criar_portal(usuario.tenant_id, _url_publica(request))}
    except AssinaturaIndisponivel as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        registrar("erro", "portal_assinatura_falhou", excecao=exc, usuario=usuario.id)
        raise HTTPException(status_code=503, detail="Não consegui abrir o portal de assinatura agora.") from exc


@router.post("/api/stripe/webhook")
async def stripe_webhook(request: Request) -> dict:
    """Recebe os avisos do Stripe. Sem assinatura válida (STRIPE_WEBHOOK_SECRET)
    responde 400 e não altera nada."""
    if not os.environ.get("STRIPE_WEBHOOK_SECRET"):
        raise _indisponivel(RuntimeError("STRIPE_WEBHOOK_SECRET não configurada"))
    corpo = await request.body()
    try:
        # Processar fala com o banco (síncrono): roda numa thread para não
        # travar o laço de eventos que atende as outras requisições.
        tipo = await run_in_threadpool(processar_webhook, corpo, request.headers.get("stripe-signature"))
    except WebhookInvalido as exc:
        raise HTTPException(status_code=400, detail="Assinatura do webhook inválida.") from exc
    except Exception as exc:
        # 500 faz o Stripe reenviar o evento depois — melhor do que perder a
        # mudança de status de uma assinatura.
        registrar("erro", "webhook_stripe_falhou", excecao=exc)
        raise HTTPException(status_code=500, detail="Erro ao processar o evento.") from exc
    return {"recebido": tipo}


def _exigir_cron(authorization: str | None) -> None:
    """Rotas internas do agendador: `Authorization: Bearer <CRON_SECRET>`.
    Sem segredo configurado (ou curto), ou com outro valor, recusa."""
    segredo = os.environ.get("CRON_SECRET") or ""
    recebido = (authorization or "").removeprefix("Bearer ").strip()
    if len(segredo) < 32 or not hmac.compare_digest(recebido.encode(), segredo.encode()):
        raise HTTPException(status_code=401, detail="Não autorizado.")


@router.get("/api/interno/verificar-alertas")
def verificar_alertas(authorization: str | None = Header(default=None)) -> dict:
    """Alertas de operação (item 9): custo de IA x receita e fila atrasada.
    Agendado a cada 5 minutos."""
    _exigir_cron(authorization)
    return alertas.verificar()


@router.get("/api/interno/reconciliar-assinaturas")
def reconciliar_assinaturas(authorization: str | None = Header(default=None)) -> dict:
    """Reconciliação diária com o Stripe (chamada pelo agendador da Vercel com
    `Authorization: Bearer <CRON_SECRET>`). Sem o segredo configurado, ou com
    outro valor, recusa (falha fechada)."""
    _exigir_cron(authorization)
    try:
        return reconciliar()
    except Exception as exc:
        registrar("erro", "reconciliacao_stripe_falhou", excecao=exc)
        raise HTTPException(status_code=503, detail="Reconciliação indisponível agora.") from exc


@router.get("/api/interno/retencao")
def aplicar_retencao(authorization: str | None = Header(default=None)) -> dict:
    """G8: apaga os dados de contas canceladas há mais do prazo e os
    registros técnicos além do prazo de retenção. Agendado uma vez por dia."""
    _exigir_cron(authorization)
    try:
        exclusao = retencao.excluir_contas_canceladas()
        prazo = retencao.aplicar_retencao()
    except Exception as exc:
        registrar("erro", "retencao_falhou", excecao=exc)
        raise HTTPException(status_code=503, detail="Rotina de retenção indisponível agora.") from exc
    return {
        "exclusao": {"contas": len(exclusao["contas"]), "dias_apos_cancelar": exclusao["dias_apos_cancelar"]},
        "retencao": prazo,
    }
