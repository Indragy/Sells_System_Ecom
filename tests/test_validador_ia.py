"""Item 12: nenhum número nem SKU do texto livre da IA sai sem checagem
contra os dados calculados (payload). Se não bater, sai só a versão
determinística."""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import ai_report  # noqa: E402
from validador_ia import validar_texto  # noqa: E402

PAYLOAD = {
    "total_skus_analisados": 2,
    "skus": [
        {"sku": "FONE-01", "produto": "Fone 2000mAh", "urgencia": "Crítico", "quantidade_sugerida": 90,
         "custo_estimado_compra": 1234.56, "cobertura_dias": 12.0, "lead_time_dias": 15,
         "margem_percentual": 0.354, "data_ruptura": "2026-11-13T00:00:00"},
        {"sku": "CABO-7", "produto": "Cabo USB", "urgencia": "OK", "quantidade_sugerida": 0,
         "custo_estimado_compra": 0.0, "cobertura_dias": 40.5, "lead_time_dias": 10,
         "margem_percentual": 0.2, "data_ruptura": None},
    ],
    "financeiro": {"percentual_faturamento_comprometido": 18.27, "classificacao_saude_compra": "saudavel"},
}


def test_texto_com_numeros_dos_dados_passa():
    texto = ("FONE-01 está crítico: cobertura de 12 dias contra lead time de 15. Sugiro 90 unidades, "
             "R$ 1.234,56 (≈ R$ 1,2 mil). Margem de 35,4%. Compras = 18,3% do faturamento. "
             "Ruptura prevista em 13/11/2026. O Fone 2000mAh lidera. 2 SKUs analisados.")
    r = validar_texto(texto, PAYLOAD)
    assert r.ok, r


def test_numero_inventado_e_detectado():
    r = validar_texto("Sugiro comprar 10000 unidades do FONE-01.", PAYLOAD)
    assert not r.ok and "10000" in r.numeros_invalidos


def test_valor_em_reais_inventado_e_detectado():
    r = validar_texto("O pedido custa R$ 5.400,00.", PAYLOAD)
    assert not r.ok and r.numeros_invalidos == ["5.400,00"]


def test_sku_inventado_e_detectado():
    r = validar_texto("Atenção ao SKU MOUSE-99, que vai faltar.", PAYLOAD)
    assert not r.ok and r.skus_invalidos == ["MOUSE-99"]


def test_data_inventada_e_detectada():
    r = validar_texto("A ruptura do FONE-01 será em 02/12/2026.", PAYLOAD)
    assert not r.ok and "02/12/2026" in r.numeros_invalidos


def test_numero_dito_pelo_usuario_pode_ser_repetido():
    r = validar_texto("Ok, apliquei o teto de 30% que você pediu.", PAYLOAD, extras=["não passe de 30%"])
    assert r.ok


def _cliente_falso(texto):
    resposta = SimpleNamespace(
        stop_reason="end_turn",
        content=[SimpleNamespace(type="text", text=texto)],
        usage=SimpleNamespace(input_tokens=100, output_tokens=20, cache_read_input_tokens=0,
                              cache_creation_input_tokens=0),
    )
    return SimpleNamespace(messages=SimpleNamespace(create=lambda **kw: resposta))


def test_chat_troca_resposta_com_numero_inventado_pela_versao_deterministica(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "teste")
    texto = "===GERAR_DOCUMENTOS===\nnao\n===CONSULTAR_HISTORICO===\nnenhum\n===REPLY===\nCompre 777 unidades do FONE-01."
    monkeypatch.setattr(ai_report, "_criar_cliente", lambda timeout, **_: _cliente_falso(texto))
    reply, docs, periodo, payload = ai_report.gerar_resposta_chat("e aí?", PAYLOAD, False)
    assert "777" not in reply
    assert "não batem" in reply
    assert ai_report._resumo_curto(PAYLOAD) in reply


def test_chat_mantem_resposta_correta(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "teste")
    texto = "===GERAR_DOCUMENTOS===\nnao\n===CONSULTAR_HISTORICO===\nnenhum\n===REPLY===\nO FONE-01 precisa de 90 unidades."
    monkeypatch.setattr(ai_report, "_criar_cliente", lambda timeout, **_: _cliente_falso(texto))
    reply, *_ = ai_report.gerar_resposta_chat("e aí?", PAYLOAD, False)
    assert reply == "O FONE-01 precisa de 90 unidades."


def _payload_real():
    import pandas as pd

    from analysis import analisar_skus
    from ingest import carregar_dados

    raiz = Path(__file__).resolve().parent.parent / "data"
    dados = carregar_dados(raiz / "vendas.csv", raiz / "estoque.csv", raiz / "fornecedores.csv")
    res = analisar_skus(dados.vendas, dados.estoque, dados.fornecedores)
    return ai_report.montar_payload(res, pd.Timestamp("2026-11-01"))


def test_textos_deterministicos_do_alfred_passam_na_propria_conferencia():
    # Sem falso alarme no que o próprio Python escreve: resumo do chat e o
    # relatório completo (tabelas, justificativas, datas) a partir dos dados de exemplo.
    payload = _payload_real()
    for texto in (ai_report._resumo_curto(payload), ai_report._gerar_relatorio_mock(payload)):
        r = validar_texto(texto, payload)
        assert r.ok, r


def test_relatorio_da_ia_com_numero_inventado_cai_no_deterministico(monkeypatch):
    payload = _payload_real()
    monkeypatch.setattr(ai_report, "_criar_cliente", lambda timeout, **_: _cliente_falso("## Resumo\nCompre 98765 unidades."))
    texto = ai_report._gerar_relatorio_via_anthropic(payload, "modelo-teste")
    assert "98765" not in texto and "descartada" in texto


def test_data_iso_conferida():
    assert validar_texto("Ruptura em 2026-11-13.", PAYLOAD).ok
    r = validar_texto("Ruptura em 2026-12-25.", PAYLOAD)
    assert not r.ok and r.numeros_invalidos == ["2026-12-25"]


def test_percurso_reaproveitado_so_para_o_mesmo_objeto_e_com_o_mesmo_resultado():
    """Item 11: com a chave associada, a 2ª conferência do mesmo payload usa o
    percurso guardado; o veredito é o mesmo de sem chave. Outro objeto com a
    mesma chave (ex.: conteúdo diferente) é percorrido inteiro."""
    import copy

    import validador_ia

    textos = [
        "FONE-01: sugiro 90 unidades, R$ 1.234,56, ruptura em 13/11/2026.",
        "Sugiro comprar 10000 unidades do FONE-01.",
        "Ok, teto de 30%.",
    ]
    sem_chave = [validar_texto(t, PAYLOAD, extras=["teto de 30%"]) for t in textos]
    validador_ia._CACHE_BASES.clear()
    validador_ia.associar_chave(PAYLOAD, "impressao-teste")
    try:
        for _ in range(2):  # 1ª grava, 2ª reaproveita
            assert [validar_texto(t, PAYLOAD, extras=["teto de 30%"]) for t in textos] == sem_chave
        assert "impressao-teste" in validador_ia._CACHE_BASES
        # Extras de um pedido não vazam para o seguinte.
        assert not validar_texto("Ok, teto de 30%.", PAYLOAD).ok
        # Outro objeto, mesma chave: não usa o guardado.
        outro = copy.deepcopy(PAYLOAD)
        outro["skus"][0]["quantidade_sugerida"] = 777
        assert validar_texto("Sugiro 777 unidades do FONE-01.", outro).ok
        assert not validar_texto("Sugiro 777 unidades do FONE-01.", PAYLOAD).ok
    finally:
        validador_ia.associar_chave(None, None)
        validador_ia._CACHE_BASES.clear()
