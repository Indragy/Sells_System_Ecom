"""Relatório e exportação com a previsão de demanda (Fase 2): justificativa
com os números usados, confiança e avisos explícitos para previsões pouco
confiáveis. Nada aqui chama a API (modo mock / montagem em Python)."""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from ai_report import (  # noqa: E402
    _construir_doc_compras,
    _gerar_relatorio_mock,
    _justificativa,
    _montar_prompt,
    montar_payload,
    payload_para_ia,
)
from analysis import analisar_skus  # noqa: E402
from exportacao import gerar_csv_plano_compras  # noqa: E402

HOJE = pd.Timestamp("2026-10-01")


@pytest.fixture(autouse=True)
def _sem_calendario(tmp_path, monkeypatch):
    vazio = tmp_path / "vazio.json"
    vazio.write_text('{"datas": []}', encoding="utf-8")
    monkeypatch.setenv("ALFRED_CALENDARIO_COMERCIAL", str(vazio))


def _cenario(metodo="previsao"):
    datas = pd.date_range(end=HOJE - pd.Timedelta(days=1), periods=120, freq="D")
    estavel = pd.DataFrame({"data": datas, "sku": "EST", "quantidade": np.random.default_rng(1).poisson(40, 120)})
    intermitente = pd.DataFrame({"data": datas, "sku": "INT", "quantidade": ([3] + [0] * 6) * 17 + [3]})
    vendas = pd.concat([estavel, intermitente], ignore_index=True)
    vendas["canal"] = "Shopee"
    vendas["preco_unitario"] = 30.0
    estoque = pd.DataFrame(
        {"sku": ["EST", "INT"], "produto": ["Estável", "Intermitente"], "estoque_atual": [50, 0],
         "estoque_minimo": pd.array([10, 2], dtype="Int64"), "deposito": "Central"}
    )
    fornecedores = pd.DataFrame(
        {"sku": ["EST", "INT"], "fornecedor": "F", "lead_time_dias": 10, "lead_time_maximo_dias": 10,
         "quantidade_minima_pedido": 1, "custo_unitario": 10.0, "ativo": True}
    )
    resultado = analisar_skus(vendas, estoque, fornecedores, hoje=HOJE, metodo=metodo)
    return resultado, montar_payload(resultado, HOJE)


def test_payload_e_serializavel_e_traz_metodo_e_premissas():
    _, payload = _cenario()
    json.dumps(payload)  # numpy dentro de fatores_aplicados não pode quebrar
    assert payload["metodo_demanda"] == "previsao"
    assert payload["versao_metodo_previsao"] == "previsao-v1"
    assert payload["premissas_previsao"]
    sku = next(s for s in payload["skus"] if s["sku"] == "EST")
    assert sku["fatores_aplicados"][0]["fator"] == "demanda_base"


def test_justificativa_inclui_previsao_com_numeros_e_aviso_de_confianca_baixa():
    _, payload = _cenario()
    skus = {s["sku"]: s for s in payload["skus"]}
    est = _justificativa(skus["EST"])
    assert "Previsão: demanda base" in est and "/dia em 30 dias" in est
    intm = _justificativa(skus["INT"])
    assert skus["INT"]["confianca_previsao"] == "baixa"
    assert "⚠ Previsão de confiança BAIXA" in intm and "intermitente" in intm


def test_documento_de_compras_tem_secao_de_previsao_e_avisos_explicitos():
    _, payload = _cenario()
    doc = _construir_doc_compras(payload)
    assert "## Previsão de Demanda" in doc
    assert "| SKU | Período (dias) | Previsão | Pessimista–Otimista |" in doc
    secao = doc.split("### ⚠ Previsões Pouco Confiáveis")[1].split("###")[0]
    assert "**INT — Intermitente**" in secao
    assert "### Premissas da Previsão" in doc


def test_relatorio_mock_tem_a_mesma_secao():
    _, payload = _cenario()
    assert "### ⚠ Previsões Pouco Confiáveis" in _gerar_relatorio_mock(payload)


def test_secao_quando_a_analise_usou_media_movel():
    _, payload = _cenario(metodo="media_movel")
    doc = _construir_doc_compras(payload)
    assert "usou a média móvel ponderada 7/14/30" in doc


def test_ia_recebe_payload_sem_fatores_mas_com_a_justificativa_e_a_regra():
    _, payload = _cenario()
    enxuto = payload_para_ia(payload)
    assert all("fatores_aplicados" not in s for s in enxuto["skus"])
    assert all("justificativa_previsao" in s for s in enxuto["skus"])
    assert "fatores_aplicados" in payload["skus"][0]  # o original não é alterado
    prompt = _montar_prompt(payload)
    assert "nunca\najuste uma previsão" in prompt or "nunca ajuste uma previsão" in prompt.replace("\n", " ")
    assert '"fatores_aplicados"' not in prompt


def test_csv_exportado_traz_previsao_confianca_e_avisos_em_texto():
    _, payload = _cenario()
    df = pd.read_csv(io.BytesIO(gerar_csv_plano_compras(payload)), encoding="utf-8-sig")
    for coluna in ("previsao_periodo", "previsao_pessimista", "previsao_otimista", "confianca_previsao",
                   "justificativa_previsao", "avisos_previsao", "velocidade_media_movel"):
        assert coluna in df.columns
    assert "fatores_aplicados" not in df.columns
    intm = df.set_index("sku").loc["INT"]
    assert "intermitente" in intm["avisos_previsao"]
