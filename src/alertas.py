"""Alertas de operação (item 9).

Quatro alertas, todos enviados como evento de nível "erro" (registro.py manda
ao Sentry quando SENTRY_DSN existe; a regra de alerta no Sentry filtra pelo
nome do evento, ver PENDENCIAS_HUMANAS.md):

- ``alerta_custo_ia``: custo de IA do mês acima de 10% da receita do mês
  (assinaturas ativas x preço do plano). Sem receita e com custo > 0 também
  alerta (falha fechada: custo sem receita é o pior caso).
- ``erro_inesperado`` (5xx): já vai ao Sentry por protecao.py, uma ocorrência
  por erro.
- ``alerta_fila_atrasada``: job pendente há mais de ALFRED_ALERTA_FILA_MIN
  minutos (padrão 5).
- ``webhook_stripe_falhou``: já vai ao Sentry por rotas/conta.py.

``verificar()`` roda pela rota interna /api/interno/verificar-alertas (agendada
a cada 5 min, com CRON_SECRET). Se não conseguir ler os números, isso também
vira alerta (``alerta_verificacao_falhou``): monitor cego não pode ficar mudo.
"""

from __future__ import annotations

import os

from orcamento_ia import PLANOS, cambio_usd_brl
from registro import registrar

LIMITE_CUSTO_SOBRE_RECEITA = 0.10


def _fila_minutos() -> float:
    try:
        return float(os.environ.get("ALFRED_ALERTA_FILA_MIN", "5"))
    except ValueError:
        return 5.0


def avaliar(resumo: dict) -> list[dict]:
    """Regras puras: devolve os alertas que o resumo dispara."""
    alertas = []
    custo_brl = float(resumo.get("custo_ia_mes_usd") or 0) * cambio_usd_brl()
    receita_brl = sum(
        PLANOS.get(plano, PLANOS["recruta"])["preco_brl"] * int(n)
        for plano, n in (resumo.get("assinaturas_ativas") or {}).items()
    )
    if custo_brl > 0 and (receita_brl <= 0 or custo_brl > LIMITE_CUSTO_SOBRE_RECEITA * receita_brl):
        alertas.append(
            {
                "evento": "alerta_custo_ia",
                "custo_ia_mes_brl": round(custo_brl, 2),
                "receita_mes_brl": round(receita_brl, 2),
                "fracao": round(custo_brl / receita_brl, 4) if receita_brl else None,
            }
        )
    idade = resumo.get("fila_mais_antiga_seg")
    if idade is not None and float(idade) > _fila_minutos() * 60:
        alertas.append(
            {
                "evento": "alerta_fila_atrasada",
                "idade_min": round(float(idade) / 60, 1),
                "pendentes": int(resumo.get("fila_pendentes") or 0),
            }
        )
    return alertas


def verificar(client=None) -> dict:
    if client is None:
        from historico import _obter_client

        client = _obter_client()
    try:
        if client is None:
            raise RuntimeError("Supabase não configurado")
        resumo = client.rpc("resumo_alertas", {}).execute().data or {}
    except Exception as exc:  # noqa: BLE001 — vira alerta, não silêncio
        registrar("erro", "alerta_verificacao_falhou", excecao=exc)
        return {"alertas": ["alerta_verificacao_falhou"]}
    disparados = avaliar(resumo)
    for alerta in disparados:
        registrar("erro", alerta["evento"], **{k: v for k, v in alerta.items() if k != "evento"})
    return {"alertas": [a["evento"] for a in disparados]}
