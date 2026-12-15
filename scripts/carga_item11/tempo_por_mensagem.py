"""Tempo de servidor por mensagem com o contexto de uma análise de 1.000 SKUs,
num processo sem concorrência (item 11). Valores e contas falsos; nada real.

    python scripts/carga_item11/tempo_por_mensagem.py
"""

from __future__ import annotations

import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI)]


def main() -> None:
    apoio = subprocess.Popen([sys.executable, str(AQUI / "apoio.py")], stdout=subprocess.PIPE, text=True)  # noqa: S603
    enderecos = json.loads(apoio.stdout.readline())
    os.environ.update(
        {
            "SUPABASE_URL": enderecos["supabase"],
            "SUPABASE_ANON_KEY": "anon-falsa",
            "SUPABASE_SERVICE_ROLE_KEY": "service-falsa",
            "UPSTASH_REDIS_REST_URL": enderecos["upstash"],
            "UPSTASH_REDIS_REST_TOKEN": "token-falso",
            "STRIPE_SECRET_KEY": "sk_test_falsa",
            "STRIPE_PRICE_ID": "price_teste",
            "STRIPE_WEBHOOK_SECRET": "whsec_falsa",
            "ANTHROPIC_API_KEY": "stub-sem-valor",
            "ALFRED_PROXY_CONFIAVEL": "vercel",
            "ALFRED_SEGREDO_CONTEXTO": "segredo-falso-de-teste-de-carga",
            "ALFRED_TETO_CUSTO_IA_GLOBAL_DIA_USD": "1000",
        }
    )
    os.environ.pop("ALFRED_MODO_LOCAL", None)
    logging.disable(logging.CRITICAL)
    import rodar
    import servidor
    from fastapi.testclient import TestClient

    cliente = TestClient(servidor.app)
    try:
        payload = cliente.post(
            "/api/chat",
            data={"message": "Gere a lista de compras desta semana."},
            files=rodar._planilhas_1000_skus(),
            headers={"Authorization": "Bearer tok-2999", "x-real-ip": "10.1.1.1"},
        ).json()["analysis_context"]
        for conta in (6, 16, 26):
            contexto = rodar._contexto_da_conta(payload, conta)
            tempos = []
            for i in range(5):
                inicio = time.perf_counter()
                resposta = cliente.post(
                    "/api/chat",
                    data={"message": rodar.PERGUNTAS[i % len(rodar.PERGUNTAS)]},
                    files=[("analysis_context_gz", ("c.gz", contexto, "application/gzip"))],
                    headers={"Authorization": f"Bearer tok-{conta}", "x-real-ip": rodar._ip(conta)},
                )
                tempos.append(round((time.perf_counter() - inicio) * 1000))
                if resposta.status_code != 200:
                    raise SystemExit(f"status {resposta.status_code}")
            print("conta", conta, "ms por mensagem:", tempos, flush=True)
    finally:
        apoio.terminate()
        apoio.wait(10)


if __name__ == "__main__":
    main()
