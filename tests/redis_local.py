"""Redis de verdade para os testes, falando o protocolo REST do Upstash.

Sobe um `redis-server` temporário (se o binário existir) e um servidor HTTP
mínimo que aceita `POST /pipeline` com a mesma forma do Upstash
([["CMD", arg...], ...] -> [{"result": ...} | {"error": ...}]). Assim o
código de produção (protecao._enviar_upstash) roda sem mudança contra um
Redis real, com EVAL/Lua e atomicidade de verdade. Nada sai da máquina.
"""

from __future__ import annotations

import json
import shutil
import socket
import subprocess
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def disponivel() -> bool:
    return shutil.which("redis-server") is not None


def _porta_livre() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class _Resp:
    """Cliente RESP mínimo (uma conexão por thread do servidor HTTP)."""

    def __init__(self, porta: int):
        self.sock = socket.create_connection(("127.0.0.1", porta))
        self.arquivo = self.sock.makefile("rb")

    def comando(self, partes: list):
        corpo = [f"*{len(partes)}\r\n".encode()]
        for p in partes:
            b = str(p).encode() if not isinstance(p, bytes) else p
            corpo.append(f"${len(b)}\r\n".encode() + b + b"\r\n")
        self.sock.sendall(b"".join(corpo))
        return self._ler()

    def _ler(self):
        linha = self.arquivo.readline().rstrip(b"\r\n")
        tipo, resto = linha[:1], linha[1:].decode()
        if tipo == b"+":
            return resto
        if tipo == b"-":
            raise RuntimeError(resto)
        if tipo == b":":
            return int(resto)
        if tipo == b"$":
            n = int(resto)
            if n < 0:
                return None
            dado = self.arquivo.read(n + 2)[:-2]
            return dado.decode()
        if tipo == b"*":
            n = int(resto)
            return None if n < 0 else [self._ler() for _ in range(n)]
        raise RuntimeError(f"resposta inesperada: {linha!r}")


class RedisLocal:
    def __init__(self):
        self.dir = tempfile.mkdtemp()
        self.porta = _porta_livre()
        self.proc = subprocess.Popen(  # noqa: S603 — binário local, argumentos fixos
            ["redis-server", "--port", str(self.porta), "--save", "", "--appendonly", "no", "--dir", self.dir],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for _ in range(100):
            try:
                _Resp(self.porta).comando(["PING"])
                break
            except OSError:
                time.sleep(0.05)
        local = threading.local()
        porta = self.porta
        self.desligado = False
        dono = self

        class Handler(BaseHTTPRequestHandler):
            disable_nagle_algorithm = True  # resposta sem a espera de ~40 ms do ACK atrasado

            def log_message(self, *a):
                pass

            def do_POST(self):  # noqa: N802
                if dono.desligado:
                    self.send_response(503)
                    self.end_headers()
                    return
                comandos = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if not hasattr(local, "c"):
                    local.c = _Resp(porta)
                saida = []
                for cmd in comandos:
                    try:
                        saida.append({"result": local.c.comando(cmd)})
                    except RuntimeError as exc:
                        saida.append({"error": str(exc)})
                corpo = json.dumps(saida).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(corpo)))
                self.end_headers()
                self.wfile.write(corpo)

        self.http = ThreadingHTTPServer(("127.0.0.1", _porta_livre()), Handler)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.http.server_address[1]}"

    def limpar(self):
        _Resp(self.porta).comando(["FLUSHALL"])

    def parar(self):
        self.http.shutdown()
        self.proc.terminate()
        self.proc.wait(5)
        shutil.rmtree(self.dir, ignore_errors=True)
