"""Voz local (src/voz/): só com ALFRED_VOZ=1, no próprio computador do usuário."""

from __future__ import annotations

import json
import os

from fastapi import APIRouter, Body, HTTPException, Request
from fastapi.responses import StreamingResponse

from registro import registrar

router = APIRouter()


# ---------------------------------------------------------------------------
# Voz local (src/voz/): só com ALFRED_VOZ=1, quando o Alfred roda no próprio
# computador do usuário — o microfone e o alto-falante são os da máquina do
# servidor. Na nuvem estas rotas respondem "indisponível" e as bibliotecas de
# voz nunca são importadas.
# ---------------------------------------------------------------------------


def _voz_ligada() -> bool:
    return os.environ.get("ALFRED_VOZ") == "1"


def _exigir_voz_local(request: Request) -> None:
    """Só o próprio computador controla o microfone: pedido que passou por
    proxy (X-Forwarded-For) ou veio de outro endereço é recusado."""
    if not _voz_ligada():
        raise HTTPException(status_code=404)
    host = request.client.host if request.client else ""
    if host not in ("127.0.0.1", "::1", "localhost", "testclient") or request.headers.get("x-forwarded-for"):
        raise HTTPException(status_code=403, detail="A voz só pode ser controlada no próprio computador do Alfred.")


@router.get("/api/voz/config")
def voz_config(request: Request) -> dict:
    if not _voz_ligada():
        return {"disponivel": False}
    _exigir_voz_local(request)
    from voz import config as config_voz
    from voz.servico import obter_servico

    atual = config_voz.carregar()
    return {
        "disponivel": True,
        "entrada": atual.entrada,
        "resposta": atual.resposta,
        "voz": atual.voz,
        "vozes": list(config_voz.VOZES_PT_BR),
        "estado": obter_servico().estado,
    }


@router.put("/api/voz/config")
def voz_salvar_config(request: Request, corpo: dict = Body(...)) -> dict:
    _exigir_voz_local(request)
    from voz import config as config_voz
    from voz.servico import obter_servico

    novo = config_voz.atualizar(corpo if isinstance(corpo, dict) else {})
    obter_servico().aplicar_config()
    return {"disponivel": True, "entrada": novo.entrada, "resposta": novo.resposta, "voz": novo.voz}


@router.get("/api/voz/eventos")
async def voz_eventos(request: Request) -> StreamingResponse:
    """Server-Sent Events: estado da escuta, "Alfred" ouvido e o texto
    transcrito — a tela envia esse texto ao chat como se fosse digitado."""
    _exigir_voz_local(request)
    import asyncio
    import queue as fila_mod

    from voz.servico import obter_servico

    servico = obter_servico()
    fila = servico.assinar()

    async def gerar():
        try:
            while not await request.is_disconnected():
                try:
                    evento = await asyncio.to_thread(fila.get, True, 15)
                    yield f"data: {json.dumps(evento, ensure_ascii=False)}\n\n"
                except fila_mod.Empty:
                    yield ": ainda aqui\n\n"  # mantém a conexão aberta
        finally:
            servico.cancelar_assinatura(fila)

    return StreamingResponse(gerar(), media_type="text/event-stream", headers={"Cache-Control": "no-store"})


@router.post("/api/voz/falar")
def voz_falar(request: Request, corpo: dict = Body(...)) -> dict:
    _exigir_voz_local(request)
    from voz import config as config_voz
    from voz.servico import obter_servico

    texto = (corpo or {}).get("texto") if isinstance(corpo, dict) else None
    if not isinstance(texto, str) or not texto.strip():
        raise HTTPException(status_code=400, detail="'texto' é obrigatório.")
    if not config_voz.carregar().resposta:
        return {"falando": False, "motivo": "resposta por voz desligada"}
    return {"falando": obter_servico().falar(texto[:20000])}


@router.post("/api/voz/parar")
def voz_parar(request: Request) -> dict:
    _exigir_voz_local(request)
    from voz.servico import obter_servico

    obter_servico().parar_fala()
    return {"ok": True}


def _iniciar_voz() -> None:
    """Liga a escuta ao subir o servidor, se "entrada por voz" estiver salva
    como ligada. Em segundo plano: carregar os modelos leva alguns segundos e
    não pode atrasar a abertura do Alfred."""
    from voz.servico import obter_servico

    try:
        obter_servico().aplicar_config()
        obter_servico().preaquecer()
    except Exception as exc:  # noqa: BLE001 — voz com problema nunca impede o Alfred de abrir
        registrar("erro", "voz_inicio_falhou", excecao=exc)


if _voz_ligada():
    import threading

    threading.Thread(target=_iniciar_voz, name="alfred-voz-inicio", daemon=True).start()
