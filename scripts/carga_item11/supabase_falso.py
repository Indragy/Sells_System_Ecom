"""Supabase falso para o teste de carga do item 11 (nada sai da máquina).

Responde o mínimo que o caminho do chat usa:
- GET  /auth/v1/user            Bearer tok-NNNNN -> {"id": "conta-NNNNN"}
- GET  /rest/v1/assinaturas     assinatura ativa da conta (plano pela conta)
- POST /rest/v1/<tabela>        guarda a linha em memória (ia_uso, chat_logs...)
- POST /rest/v1/rpc/<função>    null
- GET  /__dump                  linhas gravadas (para o relatório de custo)
Cada resposta pode esperar SUPABASE_LATENCIA_MS (padrão 0), para simular a
distância até o banco. As contas são sintéticas: N_CONTAS (padrão 3000).
"""

from __future__ import annotations

import json
import os
import threading
import time
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

N_CONTAS = int(os.environ.get("N_CONTAS", "3000"))
PLANOS = ["recruta", "cabo", "cabo", "essencial", "essencial", "essencial", "pro_start", "pro_start", "pro", "pro"]
LATENCIA = float(os.environ.get("SUPABASE_LATENCIA_MS", "0")) / 1000


def plano_da_conta(n: int) -> str:
    return PLANOS[n % len(PLANOS)]


class Estado:
    def __init__(self):
        self.trava = threading.Lock()
        self.linhas: dict[str, list] = {}
        self.chamadas: Counter = Counter()


ESTADO = Estado()


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    disable_nagle_algorithm = True  # sem isso, cada resposta espera ~40 ms (ACK atrasado)

    def log_message(self, *a):
        pass

    def _json(self, status: int, corpo) -> None:
        dados = json.dumps(corpo).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def _corpo(self):
        n = int(self.headers.get("Content-Length") or 0)
        return json.loads(self.rfile.read(n) or b"null") if n else None

    def do_GET(self):  # noqa: N802
        if LATENCIA:
            time.sleep(LATENCIA)
        u = urlparse(self.path)
        with ESTADO.trava:
            ESTADO.chamadas[f"GET {u.path}"] += 1
        if u.path == "/auth/v1/user":
            token = (self.headers.get("Authorization") or "").removeprefix("Bearer ").strip()
            if not token.startswith("tok-"):
                return self._json(401, {"msg": "token inválido"})
            n = int(token[4:])
            if not 0 <= n < N_CONTAS:
                return self._json(401, {"msg": "token inválido"})
            return self._json(200, {"id": f"conta-{n:05d}", "email": None})
        if u.path == "/rest/v1/assinaturas":
            tenant = parse_qs(u.query).get("tenant_id", [""])[0].removeprefix("eq.")
            if not tenant.startswith("conta-"):
                return self._json(200, [])
            n = int(tenant[6:])
            return self._json(
                200,
                [{"tenant_id": tenant, "status": "active", "plano": plano_da_conta(n), "price_id": "price_teste"}],
            )
        if u.path == "/__dump":
            with ESTADO.trava:
                return self._json(200, {"linhas": ESTADO.linhas, "chamadas": dict(ESTADO.chamadas)})
        return self._json(200, [])

    def do_POST(self):  # noqa: N802
        if LATENCIA:
            time.sleep(LATENCIA)
        u = urlparse(self.path)
        corpo = self._corpo()
        with ESTADO.trava:
            ESTADO.chamadas[f"POST {u.path}"] += 1
            if u.path.startswith("/rest/v1/") and not u.path.startswith("/rest/v1/rpc/"):
                tabela = u.path.rsplit("/", 1)[1]
                linhas = corpo if isinstance(corpo, list) else [corpo]
                ESTADO.linhas.setdefault(tabela, []).extend(linhas)
                return self._json(201, linhas)
        return self._json(200, None)

    do_PATCH = do_POST  # noqa: N815


def subir(porta: int) -> ThreadingHTTPServer:
    servidor = ThreadingHTTPServer(("127.0.0.1", porta), Handler)
    servidor.daemon_threads = True
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    return servidor
