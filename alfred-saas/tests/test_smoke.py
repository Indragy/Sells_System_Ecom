"""Testes de fumaça da Fase 0: só provam que o esqueleto do repo instala e
roda (CLI e API). Nenhuma lógica de negócio ainda — isso chega nas fases
seguintes, com seus próprios testes.
"""
from __future__ import annotations

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from alfred.api.main import app as api_app
from alfred.cli import app as cli_app


def test_cli_versao_roda_sem_erro():
    resultado = CliRunner().invoke(cli_app, ["versao"])
    assert resultado.exit_code == 0
    assert "Alfred SaaS" in resultado.stdout


def test_api_health_responde_ok():
    resposta = TestClient(api_app).get("/health")
    assert resposta.status_code == 200
    assert resposta.json() == {"status": "ok"}
