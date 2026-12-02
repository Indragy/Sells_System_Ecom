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
import re
import sys
import traceback
from datetime import datetime, timezone

_NIVEIS = ("info", "aviso", "erro")
_sentry_iniciado = False

# Defesa em profundidade: mesmo que uma exceção traga um segredo na mensagem
# (ex.: erro de biblioteca que repete a URL com a chave), ele sai mascarado.
_VARIAVEL_SECRETA = re.compile(r"KEY|TOKEN|SECRET|SENHA|PASSWORD|CHAVE|DSN", re.I)
_PADROES_SEGREDO = re.compile(
    r"sk-ant-[A-Za-z0-9_\-]{8,}|\b[sr]k_(?:live|test)_[0-9A-Za-z]{8,}|\bwhsec_[0-9A-Za-z]{8,}"
    r"|\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}|\bAPP_USR-[0-9A-Za-z\-]{8,}"
    r"|(?i:bearer)\s+[A-Za-z0-9._\-]{12,}"
)


def mascarar_segredos(texto: str) -> str:
    """Troca por [segredo removido] os valores das variáveis de ambiente
    sensíveis e qualquer coisa com formato de chave/token."""
    for nome, valor in os.environ.items():
        if valor and len(valor) >= 8 and _VARIAVEL_SECRETA.search(nome):
            texto = texto.replace(valor, "[segredo removido]")
    return _PADROES_SEGREDO.sub("[segredo removido]", texto)


def _iniciar_sentry() -> bool:
    global _sentry_iniciado
    if _sentry_iniciado:
        return True
    dsn = os.environ.get("SENTRY_DSN")
    if not dsn:
        return False
    try:
        import sentry_sdk  # opcional: só existe quando o monitor é ligado

        sentry_sdk.init(
            dsn=dsn,
            traces_sample_rate=0.0,
            send_default_pii=False,
            before_send=lambda evento, _dica: json.loads(mascarar_segredos(json.dumps(evento, default=str))),
        )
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
    print(mascarar_segredos(json.dumps(linha, ensure_ascii=False, default=str)), file=sys.stdout, flush=True)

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
