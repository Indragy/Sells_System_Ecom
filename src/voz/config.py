"""As duas opções de voz (entrada e resposta) e a voz escolhida, salvas num
arquivo JSON no computador do usuário — ficam valendo entre reinícios."""

from __future__ import annotations

import json
import os
import threading
from dataclasses import asdict, dataclass
from pathlib import Path

VOZES_PT_BR = ("pf_dora", "pm_alex", "pm_santa")
_trava = threading.Lock()


@dataclass
class ConfigVoz:
    entrada: bool = False  # ouvir "Alfred" e transcrever a pergunta
    resposta: bool = False  # ler a resposta em voz alta
    voz: str = "pf_dora"


def caminho_config() -> Path:
    return Path(os.environ.get("ALFRED_VOZ_CONFIG") or Path.home() / ".alfred" / "voz.json")


def carregar() -> ConfigVoz:
    try:
        dados = json.loads(caminho_config().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ConfigVoz()
    config = ConfigVoz()
    if isinstance(dados.get("entrada"), bool):
        config.entrada = dados["entrada"]
    if isinstance(dados.get("resposta"), bool):
        config.resposta = dados["resposta"]
    if dados.get("voz") in VOZES_PT_BR:
        config.voz = dados["voz"]
    return config


def salvar(config: ConfigVoz) -> None:
    caminho = caminho_config()
    with _trava:
        caminho.parent.mkdir(parents=True, exist_ok=True)
        temporario = caminho.with_suffix(".tmp")
        temporario.write_text(json.dumps(asdict(config), ensure_ascii=False), encoding="utf-8")
        temporario.replace(caminho)  # troca atômica: nunca deixa o arquivo pela metade


def atualizar(alteracoes: dict) -> ConfigVoz:
    """Aplica só os campos válidos de `alteracoes` e salva."""
    config = carregar()
    if isinstance(alteracoes.get("entrada"), bool):
        config.entrada = alteracoes["entrada"]
    if isinstance(alteracoes.get("resposta"), bool):
        config.resposta = alteracoes["resposta"]
    if alteracoes.get("voz") in VOZES_PT_BR:
        config.voz = alteracoes["voz"]
    salvar(config)
    return config
