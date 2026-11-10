"""Teto diário de gasto com a IA por empresa (auditoria independente de
10/11/2026). Conta o custo estimado de cada execução (src/config_ia.py) e,
passado o teto do dia, o chat responde só com as contas do Alfred.

Teto: ALFRED_TETO_CUSTO_IA_DIA_USD (padrão US$ 2,00 por empresa por dia;
0 desliga o teto). Contagem no Upstash/Redis quando configurado (vale para
todos os servidores); senão, na memória do servidor.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone

from registro import registrar

_memoria: dict[str, float] = {}


def teto_diario_usd() -> float:
    try:
        return max(float(os.environ.get("ALFRED_TETO_CUSTO_IA_DIA_USD", "2") or 0), 0.0)
    except ValueError:
        return 2.0


def _chave(tenant_id: str) -> str:
    return f"alfred:custo_ia:{tenant_id}:{datetime.now(timezone.utc):%Y-%m-%d}"


def gasto_hoje(tenant_id: str) -> float:
    from protecao import _enviar_upstash, _redis_configurado

    if _redis_configurado():
        try:
            url, token = _redis_configurado()
            valor = _enviar_upstash(url, token, [["GET", _chave(tenant_id)]])[0].get("result")
            return float(valor or 0)
        except Exception as exc:  # noqa: BLE001 — Redis fora do ar: vale a memória
            registrar("aviso", "cota_ia_redis_indisponivel", excecao=exc)
    return _memoria.get(_chave(tenant_id), 0.0)


def registrar_gasto(tenant_id: str, custo_usd: float | None) -> None:
    if not custo_usd or custo_usd <= 0:
        return
    from protecao import _enviar_upstash, _redis_configurado

    chave = _chave(tenant_id)
    _memoria[chave] = _memoria.get(chave, 0.0) + float(custo_usd)
    if _redis_configurado():
        try:
            url, token = _redis_configurado()
            _enviar_upstash(url, token, [["INCRBYFLOAT", chave, str(custo_usd)], ["EXPIRE", chave, 2 * 86400]])
        except Exception as exc:  # noqa: BLE001
            registrar("aviso", "cota_ia_redis_indisponivel", excecao=exc)


def excedeu(tenant_id: str) -> bool:
    teto = teto_diario_usd()
    return teto > 0 and gasto_hoje(tenant_id) >= teto


def limpar() -> None:
    """Só para testes."""
    _memoria.clear()
