"""Logs estruturados em JSON, sem dados pessoais.

Use sempre `logger.info("evento", extra={"campo": valor})`. Campos com nomes
que costumam carregar dados pessoais são descartados antes de ir para o log,
como rede de segurança (a regra principal é nunca passá-los).
"""

from __future__ import annotations

import json
import logging
from datetime import UTC, datetime
from typing import Any

# Nomes de campo que nunca podem aparecer em log (LGPD).
PII_FIELDS = frozenset(
    {"nome", "name", "cpf", "cnpj_comprador", "endereco", "address", "telefone", "phone", "email"}
)

# Atributos padrão de LogRecord, que não são "extras" do evento.
_RESERVED = frozenset(vars(logging.makeLogRecord({})).keys()) | {"message", "asctime"}


class JsonFormatter(logging.Formatter):
    """Formata cada registro como uma linha JSON."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "ts": datetime.fromtimestamp(record.created, tz=UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "event": record.getMessage(),
        }
        for key, value in vars(record).items():
            if key in _RESERVED or key.startswith("_"):
                continue
            if key.lower() in PII_FIELDS:
                continue
            payload[key] = value
        if record.exc_info:
            payload["exc"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging(level: str = "INFO") -> None:
    """Configura o logger raiz para emitir JSON no stderr."""
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())
    root = logging.getLogger()
    root.handlers[:] = [handler]
    root.setLevel(level.upper())
