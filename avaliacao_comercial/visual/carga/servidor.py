"""Sobe o Alfred atual com a IA simulada (stub de auditoria_100usuarios), sem
rede e sem crédito, gravando o log do stub aqui (nada fora de visual/)."""

import os
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
AUDITORIA = AQUI.parents[2] / "auditoria_100usuarios"
sys.path.insert(0, str(AUDITORIA))

import servidor_stub  # noqa: E402

servidor_stub.LOG = AQUI / "stub_chamadas.jsonl"
app = servidor_stub.app

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("PORTA", "8031")), log_level="warning")
