"""Sobe o Alfred real (api/index.py) com o cliente da Anthropic trocado por um
stub: nada sai para a internet e nenhum crédito é gasto.

Variáveis:
  STUB_LATENCIA_S   segundos que cada chamada "à IA" demora (padrão 6)
  STUB_FALHA        "" | "429" | "timeout" | "500" — faz toda chamada falhar assim
  PORTA             padrão 8020
O stub registra em logs/stub_chamadas.jsonl o tamanho (caracteres) do system
prompt e das mensagens de cada chamada, para estimar tokens.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path[:0] = [str(RAIZ / "api"), str(RAIZ / "src")]
os.environ.setdefault("ALFRED_MODO_LOCAL", "1")
os.environ.setdefault("ALFRED_PROXY_CONFIAVEL", "vercel")  # x-real-ip distingue os usuários simulados
os.environ["ANTHROPIC_API_KEY"] = "stub-sem-valor"  # liga o caminho "anthropic"; o cliente é trocado abaixo
os.environ.pop("ANTHROPIC_BASE_URL", None)

import ai_report  # noqa: E402
import anthropic  # noqa: E402
import httpx  # noqa: E402

LOG = AQUI / "logs" / "stub_chamadas.jsonl"


class _Mensagens:
    def create(self, **kw):
        LOG.parent.mkdir(exist_ok=True)
        with LOG.open("a") as f:
            f.write(
                json.dumps(
                    {
                        "system_chars": len(json.dumps(kw.get("system"), ensure_ascii=False)),
                        "messages_chars": len(json.dumps(kw.get("messages"), ensure_ascii=False, default=str)),
                        "tools_chars": len(json.dumps(kw.get("tools"), ensure_ascii=False)),
                        "max_tokens": kw.get("max_tokens"),
                    }
                )
                + "\n"
            )
        falha = os.environ.get("STUB_FALHA", "")
        req = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
        if falha == "429":
            raise anthropic.RateLimitError("rate limited (stub)", response=httpx.Response(429, request=req), body=None)
        if falha == "500":
            raise anthropic.InternalServerError("erro (stub)", response=httpx.Response(500, request=req), body=None)
        if falha == "timeout":
            raise anthropic.APITimeoutError(request=req)
        time.sleep(float(os.environ.get("STUB_LATENCIA_S", "6")))
        texto = "Resumo: priorize os itens em risco de ruptura listados no plano. (resposta do stub)"
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text=texto)],
            stop_reason="end_turn",
            usage=SimpleNamespace(
                input_tokens=0, output_tokens=0, cache_read_input_tokens=0, cache_creation_input_tokens=0
            ),
        )


def _cliente_stub(*_a, **_k):
    return SimpleNamespace(messages=_Mensagens())


ai_report._criar_cliente = _cliente_stub
from index import app  # noqa: E402,F401  (cada processo importa este módulo e recebe o stub)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "servidor_stub:app",
        host="127.0.0.1",
        port=int(os.environ.get("PORTA", "8020")),
        workers=int(os.environ.get("PROCESSOS", "1")),
        log_level="warning",
    )
