"""Assinatura da análise que fica guardada no navegador.

O resultado da análise (payload) volta do navegador a cada mensagem e na
exportação. Sem assinatura, qualquer um podia alterar números e o Alfred
os usaria como se fossem dele (auditoria independente de 10/11/2026). Aqui
o servidor assina com HMAC-SHA256 (chave secreta do servidor + empresa) e
recusa o que voltar alterado ou de outra empresa.

Chave: ALFRED_SEGREDO_CONTEXTO; sem ela, derivada da chave secreta do
Supabase; sem nenhuma (modo local), uma chave aleatória por execução — ao
reiniciar o Alfred, a análise antiga deixa de valer e o usuário reenvia as
planilhas.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets

CAMPO = "_assinatura"
_CHAVE_DA_EXECUCAO = secrets.token_bytes(32)


def _chave() -> bytes:
    propria = os.environ.get("ALFRED_SEGREDO_CONTEXTO")
    if propria:
        return propria.encode("utf-8")
    service = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if service:
        return hashlib.sha256(b"alfred-contexto:" + service.encode("utf-8")).digest()
    return _CHAVE_DA_EXECUCAO


def _normalizar(valor):
    """Mesma forma no Python e depois de passar pelo JavaScript do navegador
    (que escreve 5.0 como 5)."""
    if isinstance(valor, float) and valor.is_integer():
        return int(valor)
    if isinstance(valor, dict):
        return {str(k): _normalizar(v) for k, v in valor.items() if k != CAMPO}
    if isinstance(valor, (list, tuple)):
        return [_normalizar(v) for v in valor]
    return valor


def _assinatura(payload: dict, tenant_id: str) -> str:
    texto = json.dumps(_normalizar(payload), sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hmac.new(_chave(), f"{tenant_id}\n{texto}".encode(), hashlib.sha256).hexdigest()


def assinar(payload: dict | None, tenant_id: str) -> dict | None:
    if not isinstance(payload, dict):
        return payload
    assinado = dict(payload)
    assinado.pop(CAMPO, None)
    assinado[CAMPO] = _assinatura(assinado, tenant_id)
    return assinado


# Item 11: a análise de uma loja de 1.000 SKUs volta do navegador a cada
# mensagem (~4 MB) e conferir a assinatura custava ~0,2 s de CPU por mensagem.
# Guardamos a impressão digital (SHA-256) dos BYTES já conferidos, por empresa
# e chave: os mesmos bytes dão o mesmo conteúdo e a mesma resposta. Só
# resultados positivos entram; o limite evita crescer sem fim.
_CONFERIDOS: dict[str, None] = {}
_MAX_CONFERIDOS = 4096


def impressao(bruto: str | bytes, tenant_id: str) -> str:
    """Impressão digital dos bytes do contexto, por chave e empresa."""
    return _impressao(bruto, tenant_id)


def _impressao(bruto: str | bytes, tenant_id: str) -> str:
    dados = bruto.encode("utf-8") if isinstance(bruto, str) else bruto
    chave = hashlib.sha256(_chave()).hexdigest()
    return hashlib.sha256(f"{chave}\n{tenant_id}\n".encode() + dados).hexdigest()


def conferir(
    payload, tenant_id: str, bruto: str | bytes | None = None, impressao_bruto: str | None = None
) -> dict | None:
    """O payload, se a assinatura confere para esta empresa; senão None.
    `bruto`: o texto JSON exato de onde `payload` foi lido (opcional); com
    ele, bytes já conferidos antes não são conferidos de novo.
    `impressao_bruto`: `impressao(bruto, tenant_id)` já calculada."""
    if not isinstance(payload, dict) or not isinstance(payload.get(CAMPO), str):
        return None
    impressao = impressao_bruto or (_impressao(bruto, tenant_id) if bruto is not None else None)
    if impressao is not None and impressao in _CONFERIDOS:
        return payload
    if not hmac.compare_digest(payload[CAMPO], _assinatura(payload, tenant_id)):
        return None
    if impressao is not None:
        if len(_CONFERIDOS) >= _MAX_CONFERIDOS:
            _CONFERIDOS.pop(next(iter(_CONFERIDOS)))
        _CONFERIDOS[impressao] = None
    return payload
