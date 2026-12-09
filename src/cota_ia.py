"""Teto diário de gasto com a IA por empresa (auditoria independente de
10/11/2026). Conta o custo estimado de cada execução (src/config_ia.py) e,
passado o teto do dia, o chat responde só com as contas do Alfred.

Teto: ALFRED_TETO_CUSTO_IA_DIA_USD (padrão US$ 2,00 por empresa por dia;
0 desliga o teto). Teto por plano: ALFRED_TETO_IA_POR_PRICE, um JSON
{"<price_id do Stripe>": <US$ por dia>} — o plano da empresa vem do
price_id da assinatura. Teto global (todas as empresas somadas):
ALFRED_TETO_CUSTO_IA_GLOBAL_DIA_USD (padrão US$ 30; 0 desliga).

A cota é RESERVADA antes de chamar a IA (`reservar`, soma atômica no
Redis) e acertada depois com o custo real (`ajustar`): antes o chat só
conferia "já passou?" e somava o gasto no fim, então N mensagens
simultâneas passavam todas pelo teto. Contagem no Upstash/Redis quando
configurado (vale para todos os servidores); senão, na memória do servidor.
"""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone

from registro import registrar

_memoria: dict[str, float] = {}
_trava = threading.Lock()
_GLOBAL = "_global"


def _float_env(nome: str, padrao: float) -> float:
    try:
        return max(float(os.environ.get(nome, str(padrao)) or 0), 0.0)
    except ValueError:
        return padrao


def _price_id_do_tenant(tenant_id: str) -> str | None:
    try:
        from assinatura import cobranca_configurada, obter_assinatura

        if not cobranca_configurada():
            return None
        return (obter_assinatura(tenant_id) or {}).get("price_id")
    except Exception as exc:  # noqa: BLE001 — sem o plano, vale o teto padrão
        registrar("aviso", "cota_ia_plano_indisponivel", excecao=exc)
        return None


def teto_diario_usd(tenant_id: str | None = None) -> float:
    padrao = _float_env("ALFRED_TETO_CUSTO_IA_DIA_USD", 2.0)
    bruto = os.environ.get("ALFRED_TETO_IA_POR_PRICE")
    if not tenant_id or not bruto:
        return padrao
    try:
        por_price = json.loads(bruto)
    except ValueError:
        registrar("aviso", "cota_ia_teto_por_price_invalido")
        return padrao
    price_id = _price_id_do_tenant(tenant_id)
    if price_id in por_price:
        try:
            return max(float(por_price[price_id]), 0.0)
        except (TypeError, ValueError):
            return padrao
    return padrao


def teto_global_usd() -> float:
    return _float_env("ALFRED_TETO_CUSTO_IA_GLOBAL_DIA_USD", 30.0)


def estimativa_reserva_usd() -> float:
    """Quanto reservar antes de uma mensagem: uma conversa típica com 2
    rodadas (~25 mil tokens de entrada, 2x o máximo de saída do chat) no
    preço do modelo configurado. O custo real acerta a conta depois."""
    if "ALFRED_RESERVA_IA_USD" in os.environ:
        return _float_env("ALFRED_RESERVA_IA_USD", 0.10)
    from config_ia import PRECOS_USD_POR_MILHAO, modelo_configurado
    from ia_prompts import MAX_TOKENS_CHAT

    entrada, saida, _, _ = PRECOS_USD_POR_MILHAO.get(modelo_configurado(), (4.00, 20.00, 0, 0))
    return round((25_000 * entrada + 2 * MAX_TOKENS_CHAT * saida) / 1_000_000, 4)


def _chave(tenant_id: str) -> str:
    return f"alfred:custo_ia:{tenant_id}:{datetime.now(timezone.utc):%Y-%m-%d}"


def _somar(chave: str, valor: float) -> float:
    """Soma atômica; devolve o total novo (Redis, ou memória se não houver)."""
    from protecao import _enviar_upstash, _redis_configurado

    if _redis_configurado():
        try:
            url, token = _redis_configurado()
            resposta = _enviar_upstash(
                url, token, [["INCRBYFLOAT", chave, repr(float(valor))], ["EXPIRE", chave, 2 * 86400]]
            )
            return float(resposta[0].get("result") or 0)
        except Exception as exc:  # noqa: BLE001 — Redis fora do ar: vale a memória
            registrar("aviso", "cota_ia_redis_indisponivel", excecao=exc)
    with _trava:
        _memoria[chave] = _memoria.get(chave, 0.0) + float(valor)
        return _memoria[chave]


def reservar(tenant_id: str, estimativa_usd: float) -> bool:
    """Reserva a estimativa na cota da empresa e na global. Se alguma passar
    do teto, desfaz o que somou e nega — sem janela entre conferir e somar."""
    if estimativa_usd <= 0:
        return True
    somadas: list[str] = []
    for dono, teto in ((tenant_id, teto_diario_usd(tenant_id)), (_GLOBAL, teto_global_usd())):
        if teto <= 0:
            continue
        chave = _chave(dono)
        somadas.append(chave)
        if _somar(chave, estimativa_usd) > teto:
            for feita in somadas:
                _somar(feita, -estimativa_usd)
            return False
    return True


def ajustar(tenant_id: str, reservado_usd: float, real_usd: float | None) -> None:
    """Troca a reserva pelo custo real (devolve a sobra ou cobra a diferença)."""
    diferenca = float(real_usd or 0) - float(reservado_usd or 0)
    if abs(diferenca) < 1e-9:
        return
    if teto_diario_usd(tenant_id) > 0:
        _somar(_chave(tenant_id), diferenca)
    if teto_global_usd() > 0:
        _somar(_chave(_GLOBAL), diferenca)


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
    _somar(_chave(tenant_id), float(custo_usd))
    _somar(_chave(_GLOBAL), float(custo_usd))


def excedeu(tenant_id: str) -> bool:
    teto = teto_diario_usd(tenant_id)
    if teto > 0 and gasto_hoje(tenant_id) >= teto:
        return True
    teto_global = teto_global_usd()
    return teto_global > 0 and gasto_hoje(_GLOBAL) >= teto_global


def limpar() -> None:
    """Só para testes."""
    _memoria.clear()
