"""Bateria da auditoria de 05/11/2026 (T01-T21) como teste permanente.

Os cenários e o resultado esperado de cada um vivem em
`avaliacao/testes_alfred.py` (escritos pelo auditor, conferidos à mão) —
este arquivo só os executa dentro da suíte, para que nenhum volte a falhar
sem o CI perceber. Não altere o "esperado" daqui: ele é o gabarito.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

_CAMINHO = Path(__file__).resolve().parent.parent / "avaliacao" / "testes_alfred.py"
_spec = importlib.util.spec_from_file_location("bateria_auditoria", _CAMINHO)
bateria = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bateria)


# Casos ainda em correção (xfail estrito: quando passar a funcionar, o teste
# acusa XPASS e o id tem de sair desta lista — ela só pode encolher).
PENDENTES: set[str] = {"T07", "T10", "T11", "T12", "T13", "T14", "T15", "T19"}


def _parametros():
    for caso in bateria.CASOS:
        marcas = [pytest.mark.xfail(strict=True, reason="correção em andamento")] if caso[0] in PENDENTES else []
        yield pytest.param(caso, id=f"{caso[0]}-{caso[1][:40]}", marks=marcas)


@pytest.mark.parametrize("caso", list(_parametros()))
def test_caso_da_bateria_da_auditoria(caso):
    id_, titulo, _area, funcao = caso
    ok, obtido, esperado = funcao()
    assert ok, f"{id_} {titulo}\n  esperado: {esperado}\n  obtido:   {obtido}"
