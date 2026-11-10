"""Achado 5 da auditoria de 10/11/2026: 'prazo_pagamento_dias' era lido e
descartado — pagar a prazo ou à vista não pesava na escolha do fornecedor.

Regra: só entre fornecedores que chegam antes da ruptura. Padrão: o prazo
de pagamento desempata (mesmo custo total e mesmo prazo de entrega). Com
ALFRED_TAXA_PRAZO_PAGAMENTO_MENSAL (% ao mês), o custo é comparado a valor
presente: custo / (1 + taxa)^(dias/30)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "avaliacao"))

from testes_alfred import estoque_linha, forn_linha, rodar, vendas_constantes  # noqa: E402


def _escolhido(forns):
    res, av, erro = rodar(vendas_constantes("P1", 5), [estoque_linha("P1", 100, minimo=0)], forns)
    assert erro is None, erro
    return res.resumo.iloc[0], av


def test_por_padrao_o_prazo_de_pagamento_desempata(monkeypatch):
    monkeypatch.delenv("ALFRED_TAXA_PRAZO_PAGAMENTO_MENSAL", raising=False)
    x, _ = _escolhido([forn_linha("P1", "A vista", custo=10, prazo_pagamento_dias=0),
                       forn_linha("P1", "A prazo", custo=10, prazo_pagamento_dias=60)])
    assert x["fornecedor_recomendado"] == "A prazo"
    assert x["rastreabilidade"]["dados"]["prazo_pagamento_dias"] == 60
    motivo = x["fornecedores_descartados"][0]["motivo"]
    assert "pagamento" in motivo


def test_por_padrao_mais_barato_a_vista_ganha_de_mais_caro_a_prazo(monkeypatch):
    monkeypatch.delenv("ALFRED_TAXA_PRAZO_PAGAMENTO_MENSAL", raising=False)
    x, _ = _escolhido([forn_linha("P1", "A vista", custo=10, prazo_pagamento_dias=0),
                       forn_linha("P1", "A prazo", custo=10.3, prazo_pagamento_dias=60)])
    assert x["fornecedor_recomendado"] == "A vista"


def test_com_taxa_configurada_compara_a_valor_presente(monkeypatch):
    monkeypatch.setenv("ALFRED_TAXA_PRAZO_PAGAMENTO_MENSAL", "2")
    # 10,30 em 60 dias a 2% a.m. = 10,30 / 1,02² = 9,90 < 10,00 à vista
    x, _ = _escolhido([forn_linha("P1", "A vista", custo=10, prazo_pagamento_dias=0),
                       forn_linha("P1", "A prazo", custo=10.3, prazo_pagamento_dias=60)])
    assert x["fornecedor_recomendado"] == "A prazo"
    assert x["custo_total_unitario"] == pytest.approx(10.3)  # o custo da compra continua o real
    motivo = x["fornecedores_descartados"][0]["motivo"]
    assert "valor presente" in motivo


def test_prazo_de_pagamento_negativo_rejeita_a_linha():
    res, av, erro = rodar(vendas_constantes("P1", 5), [estoque_linha("P1", 100, minimo=0)],
                          [forn_linha("P1", "Bom", custo=10), forn_linha("P1", "Ruim", custo=9, prazo_pagamento_dias=-5)])
    assert erro is None
    assert res.resumo.iloc[0]["fornecedor_recomendado"] == "Bom"


def test_plano_de_compras_mostra_o_prazo_de_pagamento_do_escolhido(monkeypatch):
    from testes_alfred import HOJE

    import ai_report

    monkeypatch.delenv("ALFRED_TAXA_PRAZO_PAGAMENTO_MENSAL", raising=False)
    res, _, _ = rodar(vendas_constantes("P1", 5), [estoque_linha("P1", 0, minimo=0)],
                      [forn_linha("P1", "A prazo", custo=10, prazo_pagamento_dias=45)])
    doc = ai_report._construir_documentos(ai_report.montar_payload(res, HOJE))["plano_de_compras.md"]
    assert "pagamento em 45 dias" in doc
