"""Testes da Fase 0: configuração, logs sem dados pessoais, CLI e API."""

from __future__ import annotations

import json
import logging

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from alfred import __version__
from alfred.api.app import app as api_app
from alfred.cli import app as cli_app
from alfred.config import Settings
from alfred.log import JsonFormatter


def test_settings_defaults_to_sqlite_and_ai_disabled() -> None:
    settings = Settings(_env_file=None, anthropic_api_key=None, anthropic_model=None)
    assert settings.database_url.startswith("sqlite")
    assert settings.ai_enabled is False


def test_ai_requires_key_and_model() -> None:
    only_key = Settings(_env_file=None, anthropic_api_key="x", anthropic_model=None)
    both = Settings(_env_file=None, anthropic_api_key="x", anthropic_model="modelo-qualquer")
    assert only_key.ai_enabled is False
    assert both.ai_enabled is True


def test_json_log_drops_personal_data() -> None:
    record = logging.makeLogRecord(
        {"msg": "venda_importada", "levelname": "INFO", "sku": "ABC-1", "cpf": "123", "nome": "Ana"}
    )
    payload = json.loads(JsonFormatter().format(record))
    assert payload["event"] == "venda_importada"
    assert payload["sku"] == "ABC-1"
    assert "cpf" not in payload
    assert "nome" not in payload


def test_cli_versao() -> None:
    result = CliRunner().invoke(cli_app, ["versao"])
    assert result.exit_code == 0
    assert __version__ in result.output


def test_cli_diagnostico_does_not_leak_secrets(monkeypatch) -> None:
    from alfred import config

    config.get_settings.cache_clear()
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-segredo-que-nao-pode-vazar")
    monkeypatch.setenv("ANTHROPIC_MODEL", "modelo-teste")
    try:
        result = CliRunner().invoke(cli_app, ["diagnostico"])
    finally:
        config.get_settings.cache_clear()
    assert result.exit_code == 0
    assert "ativa" in result.output
    assert "sk-segredo" not in result.output


def test_api_health() -> None:
    response = TestClient(api_app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": __version__}
