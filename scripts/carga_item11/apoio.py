"""Sobe, num processo separado do gerador de carga, o Redis local (protocolo
REST do Upstash, tests/redis_local.py) e o Supabase falso. Imprime uma linha
JSON com os endereços e fica no ar até ser encerrado."""

from __future__ import annotations

import json
import signal
import socket
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path[:0] = [str(AQUI), str(AQUI.parents[1] / "tests")]

import redis_local  # noqa: E402
import supabase_falso  # noqa: E402


def _porta() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


if __name__ == "__main__":
    redis = redis_local.RedisLocal()
    porta = _porta()
    supabase_falso.subir(porta)
    # SIGTERM (fim da carga) vira saída normal, para o finally parar o Redis.
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    print(json.dumps({"upstash": redis.url, "supabase": f"http://127.0.0.1:{porta}"}), flush=True)
    try:
        while True:
            time.sleep(3600)
    finally:
        redis.parar()
