"""Configuração comum dos testes."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import protecao  # noqa: E402


@pytest.fixture(autouse=True)
def _limites_zerados():
    # O limite de requisições é por IP; nos testes tudo vem do mesmo
    # "cliente de teste", então cada teste começa com a contagem zerada.
    protecao.limpar_limites()
    yield
    protecao.limpar_limites()
