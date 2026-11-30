"""Registro de modos: `registrar` no arquivo do modo, `obter`/`listar` no resto do sistema."""

from __future__ import annotations

from modos.base import REGRAS_COMUNS, Modo

_MODOS: dict[str, Modo] = {}
MODO_PADRAO = "economico"


def registrar(modo: Modo) -> Modo:
    if modo.id in _MODOS:
        raise ValueError(f"Modo '{modo.id}' registrado duas vezes.")
    _MODOS[modo.id] = modo
    return modo


def obter(modo_id: str | None) -> Modo:
    """Modo pedido; id vazio ou desconhecido cai no padrão (nunca quebra o chat)."""
    return _MODOS.get(modo_id or "", _MODOS[MODO_PADRAO])


def listar() -> list[Modo]:
    return sorted(_MODOS.values(), key=lambda m: (m.ordem, m.nome))


def prompt_do_modo(modo: Modo) -> str:
    return REGRAS_COMUNS.format(nome=modo.nome, objetivo=modo.objetivo) + modo.prompt_sistema
