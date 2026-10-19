"""Testes da validação de configuração em produção (api/index.py).

Roda cada cenário num subprocesso Python limpo (em vez de
importlib.reload no processo de teste) porque `index` é importado por
outros arquivos de teste sob o mesmo nome de módulo via manipulação de
sys.path — reimportar/recarregar no mesmo processo arriscaria poluir
sys.modules para os demais testes da suíte, tornando a ordem de
execução relevante. Um subprocesso isola completamente o estado.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
API_DIR = RAIZ / "api"
SRC_DIR = RAIZ / "src"

_CODIGO_IMPORTAR_INDEX = (
    "import sys; "
    f"sys.path.insert(0, {str(SRC_DIR)!r}); "
    f"sys.path.insert(0, {str(API_DIR)!r}); "
    "import index"
)


def _rodar_import_em_subprocesso(env_extra: dict[str, str]) -> subprocess.CompletedProcess:
    import os

    env = {k: v for k, v in os.environ.items() if k not in ("VERCEL_ENV", "APP_ACCESS_CODE")}
    env.update(env_extra)
    return subprocess.run(
        [sys.executable, "-c", _CODIGO_IMPORTAR_INDEX],
        capture_output=True,
        text=True,
        env=env,
        timeout=60,
    )


def test_producao_sem_codigo_de_acesso_recusa_subir():
    resultado = _rodar_import_em_subprocesso({"VERCEL_ENV": "production"})
    assert resultado.returncode != 0
    assert "APP_ACCESS_CODE" in resultado.stderr
    assert "RuntimeError" in resultado.stderr


def test_producao_com_codigo_de_acesso_sobe_normalmente():
    resultado = _rodar_import_em_subprocesso(
        {"VERCEL_ENV": "production", "APP_ACCESS_CODE": "um-codigo-qualquer"}
    )
    assert resultado.returncode == 0, resultado.stderr


def test_fora_de_producao_sem_codigo_de_acesso_so_avisa_e_sobe():
    resultado = _rodar_import_em_subprocesso({})
    assert resultado.returncode == 0, resultado.stderr
    assert "aviso" in resultado.stdout.lower()


def test_preview_do_vercel_sem_codigo_de_acesso_so_avisa_e_sobe():
    resultado = _rodar_import_em_subprocesso({"VERCEL_ENV": "preview"})
    assert resultado.returncode == 0, resultado.stderr
