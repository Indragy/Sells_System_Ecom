"""Modos do Alfred. Para criar um modo: um arquivo neste pacote que chama
`registrar(Modo(...))`, e uma linha de import aqui."""

from modos import analise_completa, economico, lucro  # noqa: F401  (registra os modos ao importar)
from modos.registro import MODO_PADRAO, listar, obter, prompt_do_modo, registrar

__all__ = ["MODO_PADRAO", "listar", "obter", "prompt_do_modo", "registrar"]
