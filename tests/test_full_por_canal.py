"""Auditoria independente de 10/11/2026, P1: o estoque do Full era somado
ao estoque compartilhado. Central 0 / Full ML 150 / vendas só na Shopee
dava compra 0, sem alerta — e a Shopee ficaria sem produto.

Regra: o Full só atende o canal dele; conta até a venda desse canal no
horizonte da compra; o excesso não cobre os outros canais e gera alerta."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "avaliacao"))

from testes_alfred import estoque_linha, forn_linha, rodar, vendas_constantes  # noqa: E402


def _linha(vendas, estoque):
    res, avisos, erro = rodar(vendas, estoque, [forn_linha("F1", lt=10, moq=1)])
    assert erro is None, erro
    return res.resumo.iloc[0], avisos


def test_full_do_ml_nao_cobre_venda_da_shopee():
    x, _ = _linha(vendas_constantes("F1", 5, canal="Shopee"),
                  [estoque_linha("F1", 0, minimo=0), estoque_linha("F1", 150, minimo=0, deposito="Full ML")])
    assert x["estoque_full"] == 150
    assert x["quantidade_sugerida"] > 0 and x["urgencia"] == "Crítico"
    assert any("Full" in a and "Mercado Livre" in a for a in x["alertas"])


def test_full_cobre_so_o_que_o_proprio_canal_vende():
    # 5/dia no ML e 5/dia na Shopee; Full ML 600 (bem mais que o ML vende), central 100.
    vendas = vendas_constantes("F1", 5, canal="Mercado Livre") + [
        dict(v, id_pedido=v["id_pedido"] + "s", canal="Shopee") for v in vendas_constantes("F1", 5)]
    x, _ = _linha(vendas, [estoque_linha("F1", 100, minimo=0), estoque_linha("F1", 600, minimo=0, deposito="Full ML")])
    d = x["rastreabilidade"]["dados"]
    # horizonte 30 dias: o ML consome 5 x 30 = 150 do Full; os outros 450 não servem à Shopee
    assert d["estoque_full_aproveitado"] == 150 and d["estoque_disponivel"] == 250
    assert x["estoque_atual"] == 700  # o total continua aparecendo como está


def test_sem_full_nada_muda():
    x, _ = _linha(vendas_constantes("F1", 5), [estoque_linha("F1", 100, minimo=0)])
    assert x["rastreabilidade"]["dados"]["estoque_disponivel"] == 100
    assert not any("Full" in a for a in x["alertas"])


def test_full_da_amazon_e_da_shopee_pelo_nome_do_deposito():
    from ingest import _canal_do_full

    assert _canal_do_full("FBA São Paulo", None) == "Amazon"
    assert _canal_do_full("Full Shopee", None) == "Shopee"
    assert _canal_do_full("Full ML", None) == "Mercado Livre"
    assert _canal_do_full("Galpão", "full") == "Mercado Livre"


def test_recalculo_de_promocao_tambem_ignora_o_full_de_outro_canal():
    from testes_alfred import HOJE

    import ai_report

    res, _, _ = rodar(vendas_constantes("F1", 5, canal="Shopee"),
                      [estoque_linha("F1", 0, minimo=0), estoque_linha("F1", 150, minimo=0, deposito="Full ML")],
                      [forn_linha("F1", lt=10, moq=1)])
    payload = ai_report.montar_payload(res, HOJE)
    sku = payload["skus"][0]
    sku["velocidade_referencia"] = 6.0
    ai_report._recalcular_campos_dependentes_de_velocidade(sku, HOJE)
    assert sku["quantidade_sugerida"] > 0
