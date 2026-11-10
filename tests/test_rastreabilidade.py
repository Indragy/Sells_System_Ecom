"""Item 17: rastreabilidade por SKU sugerido — dados usados, regra aplicada,
fornecedor escolhido e alternativas descartadas, visível no relatório."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "avaliacao"))

from testes_alfred import HOJE, estoque_linha, forn_linha, rodar, vendas_constantes  # noqa: E402

import ai_report  # noqa: E402
from validador_ia import validar_texto  # noqa: E402


def _cenario():
    # 5/dia, disponível 60 (cobertura 12 d) + 10 em trânsito sem data = posição 70; SS manual 20.
    # Barato (LT 10) e Caro (LT 12) chegam antes da ruptura; Barato tem menor custo.
    # PP = 5 x 10 + 20 = 70; 70 <= 70 -> compra = 5 x 30 + 20 - 70 = 100 -> MOQ 50 ok -> caixa 12 -> 108.
    estoque = [estoque_linha("R1", 60, minimo=20, em_transito=10)]
    forn = [forn_linha("R1", "Barato", lt=10, custo=10.0, multiplo_caixa=12),
            forn_linha("R1", "Caro", lt=12, custo=14.0, multiplo_caixa=12),
            forn_linha("R1", "Parado", lt=5, custo=8.0, ativo="nao", multiplo_caixa=12)]
    res, avisos, erro = rodar(vendas_constantes("R1", 5), estoque, forn)
    assert erro is None, erro
    return res


def test_analise_traz_rastreabilidade_com_dados_regra_e_fornecedores():
    res = _cenario()
    x = res.resumo.iloc[0]
    assert x["quantidade_sugerida"] == 108
    r = x["rastreabilidade"]
    d = r["dados"]
    assert d["venda_media_diaria_30d"] == 5 and d["estoque_disponivel"] == 60 and d["em_transito"] == 10
    assert d["posicao_estoque"] == 70 and d["lead_time_dias"] == 10 and d["estoque_seguranca"] == 20
    assert r["calculo"]["ponto_pedido"] == 70 and r["calculo"]["necessidade_bruta"] == 100
    assert r["calculo"]["apos_moq"] == 100 and r["calculo"]["apos_multiplo_caixa"] == 108
    assert "ponto de pedido" in r["regra"] and "108" in r["regra"]
    assert r["fornecedor_escolhido"] == "Barato"
    motivos = {a["fornecedor"]: a["motivo"] for a in r["alternativas_descartadas"]}
    assert set(motivos) == {"Caro", "Parado"} and "inativo" in motivos["Parado"]


def test_sem_compra_a_regra_explica_por_que():
    res, _, _ = rodar(vendas_constantes("R2", 5), [estoque_linha("R2", 200, minimo=0)], [forn_linha("R2")])
    r = res.resumo.iloc[0]["rastreabilidade"]
    assert res.resumo.iloc[0]["quantidade_sugerida"] == 0
    assert "acima do ponto de pedido" in r["regra"]


def test_relatorio_de_compras_mostra_a_rastreabilidade_e_passa_na_conferencia():
    res = _cenario()
    payload = ai_report.montar_payload(res, HOJE)
    doc = ai_report._construir_documentos(payload)["plano_de_compras.md"]
    assert "Rastreabilidade" in doc
    trecho = doc[doc.index("Rastreabilidade"):]
    for esperado in ("R1", "Barato", "Caro", "Parado", "inativo", "70", "108"):
        assert esperado in trecho
    assert validar_texto(trecho, payload).ok


def test_promocao_recalcula_respeitando_transito_caixa_e_custo_total():
    res = _cenario()
    payload = ai_report.montar_payload(res, HOJE)
    sku = payload["skus"][0]
    sku["velocidade_referencia"] = 6.0
    ai_report._recalcular_campos_dependentes_de_velocidade(sku, HOJE)
    # PP = 6 x 10 + 20 = 80; posição 70 -> 6 x 30 + 20 - 70 = 130 -> caixa 12 -> 132
    assert sku["ponto_pedido"] == 80 and sku["quantidade_sugerida"] == 132
    assert sku["custo_estimado_compra"] == 132 * sku["custo_total_unitario"]
    assert sku["rastreabilidade"]["calculo"]["necessidade_bruta"] == 130


def test_posicao_igual_ao_ponto_de_pedido_compra_mesmo_com_erro_de_arredondamento():
    from analysis import calcular_quantidade_sugerida

    # 4,999999999999996 é o que a média de 150 un / 30 dias vira em ponto flutuante.
    qtd = calcular_quantidade_sugerida(estoque_atual=70, velocidade_referencia=4.999999999999996,
                                       ponto_pedido=69.99999999999996, estoque_seguranca=20,
                                       quantidade_minima_pedido=1, lead_time_dias=10)
    assert qtd == 100


def test_alerta_quando_pedido_minimo_forca_estoque_para_muitos_dias():
    # 0,2/dia (6 un em 30 d), estoque 0, MOQ 100 -> necessidade 0,2 x 30 = 6, compra 100 = 500 dias.
    vendas = [r for i, r in enumerate(vendas_constantes("M1", 1)) if i % 5 == 0]
    res, _, _ = rodar(vendas, [estoque_linha("M1", 0, minimo=0)], [forn_linha("M1", moq=100, custo=10.0)])
    x = res.resumo.iloc[0]
    assert x["quantidade_sugerida"] == 100
    alerta = next(a for a in x["alertas"] if "pedido mínimo" in a)
    assert "100" in alerta and "Fornecedor A" in alerta and "negocie" in alerta.lower()
    assert "R$ 1.000,00" in alerta and "100 un, quando a necessidade é de 6 un" in alerta


def test_sem_alerta_de_pedido_minimo_quando_a_compra_e_a_necessidade():
    res, _, _ = rodar(vendas_constantes("M2", 5), [estoque_linha("M2", 10, minimo=0)], [forn_linha("M2", moq=10)])
    assert not any("pedido mínimo" in a for a in res.resumo.iloc[0]["alertas"])


def test_plano_de_compras_mostra_os_alertas_de_cada_sku():
    vendas = [r for i, r in enumerate(vendas_constantes("M1", 1)) if i % 5 == 0]
    res, _, _ = rodar(vendas, [estoque_linha("M1", 0, minimo=0)], [forn_linha("M1", moq=100, custo=10.0)])
    payload = ai_report.montar_payload(res, HOJE)
    doc = ai_report._construir_documentos(payload)["plano_de_compras.md"]
    assert "## Alertas" in doc
    for alerta in res.resumo.iloc[0]["alertas"]:
        assert alerta in doc
    assert validar_texto(doc[doc.index("## Alertas"):], payload).ok


def test_relatorio_sem_ia_nao_quebra_com_produto_parado():
    # Falha 10 da auditoria de 05/11: produto sem venda tem cobertura vazia (None).
    res, _, _ = rodar(vendas_constantes("Z2", 3), [estoque_linha("Z1", 50), estoque_linha("Z2", 10)],
                      [forn_linha("Z1"), forn_linha("Z2")])
    payload = ai_report.montar_payload(res, HOJE)
    texto = ai_report._gerar_relatorio_mock(payload)
    assert "Z1" in texto and "sem venda" in texto
    assert validar_texto(texto, payload).ok
