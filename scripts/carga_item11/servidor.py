"""Alfred real (api/index.py) com a IA trocada por um stub, para o item 11.

O stub não chama a internet. Ele devolve `usage` com tokens de entrada =
caracteres do prompt ÷ 3,5 (a mesma HIPÓTESE de 03_unit_economics.md) e
STUB_TOKENS_SAIDA de saída (padrão 800, também a hipótese de lá), e espera
STUB_LATENCIA_S (padrão 0) antes de responder. O prompt é o que o produto
monta de verdade; só a conversão em tokens e a latência são hipótese.
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from types import SimpleNamespace

RAIZ = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(RAIZ / "api"), str(RAIZ / "src")]

import ai_report  # noqa: E402

CARACTERES_POR_TOKEN = 3.5


class _Mensagens:
    def create(self, **kw):
        chars = sum(
            len(json.dumps(kw.get(c), ensure_ascii=False, default=str)) for c in ("system", "messages", "tools")
        )
        time.sleep(float(os.environ.get("STUB_LATENCIA_S", "0")))
        return SimpleNamespace(
            content=[SimpleNamespace(type="text", text="Resumo: priorize os itens em risco de ruptura (stub).")],
            stop_reason="end_turn",
            usage=SimpleNamespace(
                input_tokens=round(chars / CARACTERES_POR_TOKEN),
                output_tokens=int(os.environ.get("STUB_TOKENS_SAIDA", "800")),
                cache_read_input_tokens=0,
                cache_creation_input_tokens=0,
            ),
        )


def _cliente_stub(*_a, **_k):
    return SimpleNamespace(messages=_Mensagens())


ai_report._criar_cliente = _cliente_stub
from index import app  # noqa: E402,F401
