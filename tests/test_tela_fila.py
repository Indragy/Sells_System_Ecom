"""Item 6 na tela: planilhas acima de 3,5 MB vão direto ao Storage pela fila
de análises, e o chat recebe só o contexto já calculado (sem os arquivos).

Navegador de verdade (Playwright do Node, `tests/e2e/tela_fila.js`) com a
página real (public/index.html); a API e o Storage são simulados. O contexto
vem do cálculo real do Alfred, com dados fictícios. O teste contra o Storage de
verdade fica para o ambiente de teste (seção 7). Sem Node com Playwright, pula."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "tests"))
ROTEIRO = RAIZ / "tests" / "e2e" / "tela_fila.js"


def _playwright_no_node() -> bool:
    if not shutil.which("node"):
        return False
    return subprocess.run(["node", "-e", "require('playwright')"], capture_output=True).returncode == 0  # noqa: S603,S607


pytestmark = pytest.mark.skipif(not _playwright_no_node(), reason="Node com Playwright não disponível")


@pytest.fixture(scope="module")
def arquivo_contexto(tmp_path_factory):
    from fastapi.testclient import TestClient
    from test_api_chat import _arquivos, app

    resposta = TestClient(app).post("/api/chat", data={"message": "analise"}, files=_arquivos())
    assert resposta.status_code == 200
    caminho = tmp_path_factory.mktemp("ctx") / "contexto.json"
    caminho.write_text(json.dumps(resposta.json()["analysis_context"]))
    return caminho


def _rodar(arquivo_contexto: Path, tamanho: int, status_final: str = "concluida") -> dict:
    saida = subprocess.run(  # noqa: S603
        ["node", str(ROTEIRO), str(arquivo_contexto), str(tamanho), status_final],  # noqa: S607
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert saida.returncode == 0, saida.stderr[-2000:]
    return json.loads(saida.stdout)


def test_planilha_grande_vai_pela_fila_e_o_chat_recebe_so_o_contexto(arquivo_contexto):
    r = _rodar(arquivo_contexto, 4 * 1024 * 1024)
    assert r["jobs"] == [["vendas.csv", "estoque.csv", "fornecedores.csv"]]
    assert [p["metodo"] for p in r["puts"]] == ["PUT", "PUT", "PUT"]
    assert r["puts"][0]["bytes"] == 4 * 1024 * 1024  # o arquivo inteiro foi ao Storage
    assert len(r["chat"]) == 1
    chat = r["chat"][0]
    assert not chat["tem_arquivos"]  # nenhuma planilha no pedido do chat
    assert chat["tem_contexto"]  # o contexto calculado pela fila vai junto
    assert chat["bytes"] < 4 * 1024 * 1024


def test_planilha_pequena_continua_no_envio_direto(arquivo_contexto):
    r = _rodar(arquivo_contexto, 10_000)
    assert r["jobs"] == [] and r["puts"] == []
    assert r["chat"][0]["tem_arquivos"]


def test_erro_da_fila_aparece_para_o_usuario_e_o_chat_nao_e_chamado(arquivo_contexto):
    r = _rodar(arquivo_contexto, 4 * 1024 * 1024, status_final="erro")
    assert "Planilha de estoque sem SKU." in r["erro"]
    assert r["chat"] == []
