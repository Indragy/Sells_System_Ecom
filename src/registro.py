"""
Registro estruturado do Alfred: uma linha JSON por evento na saída padrão,
que o Vercel/Cloudflare guardam e permitem filtrar (por nível, evento ou
id da requisição). Nunca registra senha, token, chave de API nem conteúdo
de planilha — só o necessário para entender o que aconteceu.

Uso:
    from registro import registrar
    registrar("erro", "falha_ia", requisicao="ab12", detalhe=repr(exc))

Para ligar um monitor de erros externo (Sentry), basta definir SENTRY_DSN:
os eventos de nível "erro" passam a ser enviados também para lá.
"""

from __future__ import annotations

import json
import os
import sys
import traceback
from datetime import datetime, timezone

_NIVEIS = ("info", "aviso", "erro")
_sentry_iniciado = False


def _iniciar_sentry() -> bool:
    global _sentry_iniciado
    if _sentry_iniciado:
        return True
    dsn = os.environ.get("SENTRY_DSN")
    if not dsn:
        return False
    try:
        import sentry_sdk  # opcional: só existe quando o monitor é ligado

        sentry_sdk.init(dsn=dsn, traces_sample_rate=0.0, send_default_pii=False)
        _sentry_iniciado = True
    except Exception:  # noqa: BLE001 — monitor fora do ar nunca derruba o app
        return False
    return True


def registrar(nivel: str, evento: str, excecao: BaseException | None = None, **campos) -> None:
    if nivel not in _NIVEIS:
        nivel = "info"
    linha = {
        "momento": datetime.now(timezone.utc).isoformat(timespec="milliseconds"),
        "nivel": nivel,
        "evento": evento,
        **{chave: valor for chave, valor in campos.items() if valor is not None},
    }
    if excecao is not None:
        linha["excecao"] = f"{type(excecao).__name__}: {excecao}"
        linha["rastro"] = "".join(traceback.format_exception(excecao))[-4000:]
    print(json.dumps(linha, ensure_ascii=False, default=str), file=sys.stdout, flush=True)

    if nivel == "erro" and _iniciar_sentry():
        try:
            import sentry_sdk

            if excecao is not None:
                sentry_sdk.capture_exception(excecao)
            else:
                sentry_sdk.capture_message(evento, level="error")
        except Exception as exc:  # noqa: BLE001 — monitor externo fora do ar nunca derruba o app
            # Fica na saída de erros (não em registrar(), para não entrar em laço).
            aviso = {"nivel": "aviso", "evento": "monitor_externo_falhou", "excecao": type(exc).__name__}
            print(json.dumps(aviso, ensure_ascii=False), file=sys.stderr, flush=True)
