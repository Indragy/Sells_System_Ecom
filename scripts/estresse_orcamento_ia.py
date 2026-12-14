"""Estresse do orçamento de IA (item 3): cada plano usado sem parar contra um
Redis de verdade (redis-server local + protocolo REST do Upstash), custo real
de cada mensagem sorteado entre 30% e 100% da reserva. Mostra o gasto do mês
contra o teto de 20% do preço. Custos SIMULADOS (sem chave da Anthropic).

Uso: python scripts/estresse_orcamento_ia.py
"""

from __future__ import annotations

import os
import random
import sys
import threading
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ), str(RAIZ / "src")]

from tests import redis_local  # noqa: E402

servidor = redis_local.RedisLocal()
os.environ.update(
    UPSTASH_REDIS_REST_URL=servidor.url,
    UPSTASH_REDIS_REST_TOKEN="token-ficticio",  # noqa: S106 — Redis local de teste, sem senha real
    ALFRED_MODO_LOCAL="0",
)
import orcamento_ia as oi  # noqa: E402

MODELO = "claude-sonnet-5"
rnd = random.Random(42)
print(f"câmbio {oi.cambio_usd_brl():.2f} BRL/USD; reserva por mensagem: {MODELO} US$ {oi.reserva_usd(MODELO):.4f}, "
      f"{oi.MODELO_ECONOMICO} US$ {oi.reserva_usd(oi.MODELO_ECONOMICO):.4f}")
print("| plano | preço R$ | teto 20% R$ | gasto R$ | % do preço | msgs principal | msgs Haiku | motivo do bloqueio |")
print("|---|---|---|---|---|---|---|---|")
try:
    for plano, dados in oi.PLANOS.items():
        oi.PLANOS[plano] = {**dados, "msgs_dia": 10**6, "msgs_minuto": 10**6}
        oi.plano_da_conta = lambda t, p=plano: p
        tenant, principal, haiku = f"estresse-{plano}", 0, 0
        lock = threading.Lock()
        motivo = None

        def usuario(tenant=tenant, lock=lock):
            global principal, haiku, motivo
            while True:
                d = oi.autorizar(tenant, e_analise=False, modelo_principal=MODELO)
                if d.resposta_bloqueio:  # trava: outra mensagem da conta em andamento
                    oi.encerrar(tenant, d, None, chamou_ia=False)
                    continue
                if not d.liberada:
                    oi.encerrar(tenant, d, None, chamou_ia=False)
                    motivo = d.motivo
                    return
                oi.encerrar(tenant, d, d.reserva_usd * rnd.uniform(0.3, 1.0), chamou_ia=True)
                with lock:
                    if d.modelo == MODELO:
                        principal += 1
                    else:
                        haiku += 1

        # 5 abas da mesma conta disparando ao mesmo tempo
        threads = [threading.Thread(target=usuario) for _ in range(5)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        gasto = oi.gasto_mes_usd(tenant) * oi.cambio_usd_brl()
        teto = oi.orcamento_mensal_brl(plano)
        preco = dados["preco_brl"]
        pct = f"{gasto / preco:.1%}" if preco else "—"
        print(f"| {plano} | {preco:.2f} | {teto:.2f} | {gasto:.2f} | {pct} | {principal} | {haiku} | {motivo} |")
        assert gasto <= teto + 1e-6
finally:
    servidor.parar()
