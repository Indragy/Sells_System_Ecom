"""Configuração comum dos testes."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

# Os testes rodam no "modo local" (sem login, só para o próprio computador),
# ligado de propósito — sem isso o Alfred se recusa a subir sem login.
os.environ.setdefault("ALFRED_MODO_LOCAL", "1")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import auditoria  # noqa: E402
import orcamento_ia  # noqa: E402
import protecao  # noqa: E402


@pytest.fixture(autouse=True)
def _limites_zerados():
    # O limite de requisições é por IP; nos testes tudo vem do mesmo
    # "cliente de teste", então cada teste começa com a contagem zerada.
    # O mesmo vale para as cotas e o orçamento de IA por conta (item 3).
    protecao.limpar_limites()
    orcamento_ia.limpar()
    auditoria.limpar()
    yield
    protecao.limpar_limites()
    orcamento_ia.limpar()
    auditoria.limpar()
