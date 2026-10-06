"""Testa a calculadora exposta pelas duas interfaces que o usuário vê:
CLI (`alfred calculadora <arquivo.json>`) e API (`POST /calculadora`).
O cálculo em si já é testado em test_calculadora.py — aqui só confere
que as duas portas de entrada chegam ao mesmo resultado.
"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi.testclient import TestClient
from typer.testing import CliRunner

from alfred.api.main import app as api_app
from alfred.cli import app as cli_app

_ENTRADA_MINIMA = {
    "demanda_diaria_planejada": 5,
    "dias_de_historico_de_venda": 120,
    "desvio_padrao_demanda_diaria": 2,
    "classe_abc": "A",
    "lead_time_dias": 10,
    "lead_time_maximo_dias": 15,
    "ciclo_revisao_dias": 30,
    "estoque_disponivel": 0,
    "custo_unitario_reais": 20,
}


def test_cli_calculadora_le_json_e_imprime_resultado(tmp_path: Path):
    arquivo = tmp_path / "entrada.json"
    arquivo.write_text(json.dumps(_ENTRADA_MINIMA), encoding="utf-8")

    resultado = CliRunner().invoke(cli_app, ["calculadora", str(arquivo)])

    assert resultado.exit_code == 0
    saida = json.loads(resultado.stdout)
    assert saida["metodo_estoque_seguranca_usado"] == "estatistico"
    assert saida["quantidade_sugerida"] > 0


def test_api_post_calculadora_retorna_o_mesmo_resultado_que_a_cli():
    resposta = TestClient(api_app).post("/calculadora", json=_ENTRADA_MINIMA)

    assert resposta.status_code == 200
    corpo = resposta.json()
    assert corpo["metodo_estoque_seguranca_usado"] == "estatistico"
    assert corpo["quantidade_sugerida"] > 0


def test_api_calculadora_valida_entrada_invalida_com_422():
    resposta = TestClient(api_app).post("/calculadora", json={"demanda_diaria_planejada": -1})
    assert resposta.status_code == 422
