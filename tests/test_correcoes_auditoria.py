"""Falhas que a auditoria de 05/11/2026 encontrou fora da bateria T01-T21.

Cada teste reproduz um problema com dados pequenos cujo resultado certo dá
para conferir à mão (regras de compra de referência: venda média = unidades
dos últimos 30 dias / 30; cobertura = disponível / venda média; ponto de
pedido = venda média x lead time + segurança; curva A primeiro).
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest

# xfail estrito enquanto a correção não entra (ver test_bateria_auditoria.PENDENTES).
pendente = pytest.mark.xfail(strict=True, reason="correção em andamento")

_CAMINHO = Path(__file__).resolve().parent.parent / "avaliacao" / "testes_alfred.py"
_spec = importlib.util.spec_from_file_location("bateria_auditoria_aux", _CAMINHO)
b = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(b)

HOJE = b.HOJE


def _rodar_ok(vendas, estoque, fornecedores, crus=None):
    res, avisos, erro = b.rodar(vendas, estoque, fornecedores, crus)
    assert erro is None, erro
    return res, avisos


# --------------------------------------------------------------- estoque por depósito
def test_mesmo_sku_em_dois_depositos_soma_o_estoque_e_separa_o_full():
    # 5/dia; galpão 100 + Full 400 = 500 disponíveis -> cobertura 100 dias, nada a comprar.
    estoque = [
        b.estoque_linha("D1", 100, deposito="Galpão SP"),
        b.estoque_linha("D1", 400, deposito="Full Mercado Livre"),
    ]
    res, avisos = _rodar_ok(b.vendas_constantes("D1", 5), estoque, [b.forn_linha("D1")])
    x = b.linha(res, "D1")
    assert x["estoque_atual"] == 500
    assert x["estoque_full"] == 400
    assert x["estoque_por_deposito"] == {"Galpão SP": 100, "Full Mercado Livre": 400}
    assert x["quantidade_sugerida"] == 0
    assert not any("duplicado" in a.lower() and "D1" in a for a in avisos)


def test_linha_repetida_no_mesmo_deposito_conta_uma_vez_e_avisa():
    estoque = [b.estoque_linha("D2", 100, deposito="Galpão SP"), b.estoque_linha("D2", 100, deposito="Galpão SP")]
    res, avisos = _rodar_ok(b.vendas_constantes("D2", 5), estoque, [b.forn_linha("D2")])
    assert b.linha(res, "D2")["estoque_atual"] == 100
    assert any("D2" in a and "repetid" in a.lower() for a in avisos)


# --------------------------------------------------------------- fornecedor
def test_unico_fornecedor_inativo_nao_e_recomendado_e_gera_alerta():
    res, _ = _rodar_ok(
        b.vendas_constantes("F1", 5), [b.estoque_linha("F1", 10)], [b.forn_linha("F1", "Desativado", ativo="nao")]
    )
    x = b.linha(res, "F1")
    assert x["fornecedor_recomendado"] is None
    assert x["quantidade_sugerida"] == 0
    assert "inativo" in (x["alerta_fornecedor"] or "").lower()


def test_nenhum_fornecedor_chega_antes_da_ruptura_alerta_em_vez_de_recomendar_calado():
    # cobertura 12 dias; os dois fornecedores levam 30 e 40 dias.
    res, _ = _rodar_ok(
        b.vendas_constantes("F2", 5),
        [b.estoque_linha("F2", 60)],
        [b.forn_linha("F2", "Lento", lt=30, lt_max=35), b.forn_linha("F2", "Mais lento", lt=40, lt_max=45)],
    )
    x = b.linha(res, "F2")
    alerta = (x["alerta_fornecedor"] or "").lower()
    assert "nenhum fornecedor chega antes da ruptura" in alerta
    assert x["fornecedor_viavel"] is False


def test_escolhe_pelo_custo_total_com_frete_e_impostos():
    # A: R$10 + frete 3 + 10% imposto = 14,00 | B: R$11 + frete 0 + 10% = 12,10 -> B.
    forn = [
        b.forn_linha("F3", "Preço baixo, frete caro", custo=10.0, frete_unitario=3.0, impostos_percentual=10),
        b.forn_linha("F3", "Frete grátis", custo=11.0, frete_unitario=0.0, impostos_percentual=10),
    ]
    res, _ = _rodar_ok(b.vendas_constantes("F3", 5), [b.estoque_linha("F3", 60)], forn)
    x = b.linha(res, "F3")
    assert x["fornecedor_recomendado"] == "Frete grátis"
    assert abs(x["custo_total_unitario"] - 12.10) < 0.01


def test_alternativas_descartadas_ficam_registradas_com_motivo():
    forn = [
        b.forn_linha("F4", "Barato lento", lt=40, lt_max=45, custo=9.0),
        b.forn_linha("F4", "Inativo", custo=5.0, ativo="nao"),
        b.forn_linha("F4", "Rápido", lt=10, lt_max=12, custo=10.0),
    ]
    res, _ = _rodar_ok(b.vendas_constantes("F4", 5), [b.estoque_linha("F4", 60)], forn)
    x = b.linha(res, "F4")
    descartados = {d["fornecedor"]: d["motivo"] for d in x["fornecedores_descartados"]}
    assert "chega" in descartados["Barato lento"].lower()
    assert "inativo" in descartados["Inativo"].lower()


def test_multiplo_de_caixa_e_moq_juntos_arredondam_para_cima():
    # necessidade 90, MOQ 100, caixa 12 -> 100 sobe para 108 (9 caixas).
    res, _ = _rodar_ok(
        b.vendas_constantes("F5", 5), [b.estoque_linha("F5", 60)], [b.forn_linha("F5", moq=100, multiplo_caixa=12)]
    )
    assert b.linha(res, "F5")["quantidade_sugerida"] == 108


# --------------------------------------------------------------- curva ABC
def test_curva_abc_por_faturamento_acumulado_80_15_5():
    from analysis import calcular_classe_abc

    # Total 1000. Acumulado: S1 90% (já passa de 80% -> A), S2 92%, S3 94%, S4 96% (passa de 95% -> fecha B),
    # resto C. A regra antiga (20%/30%/50% por contagem) dava A para S1 e S2.
    valores = {"S1": 900, "S2": 20, "S3": 20, "S4": 20, "S5": 10, "S6": 10, "S7": 10, "S8": 5, "S9": 3, "S10": 2}
    linhas = [
        {"data": HOJE - pd.Timedelta(days=1), "sku": sku, "quantidade": 1, "preco_unitario": v} for sku, v in valores.items()
    ]
    classes = calcular_classe_abc(pd.DataFrame(linhas)).to_dict()
    assert classes == {
        "S1": "A", "S2": "B", "S3": "B", "S4": "B",
        "S5": "C", "S6": "C", "S7": "C", "S8": "C", "S9": "C", "S10": "C",
    }


def test_lista_de_compra_poe_curva_a_antes_dentro_da_mesma_urgencia():
    v = b.vendas_constantes("TOP", 20, preco=500) + b.vendas_constantes("BAIXO", 1, preco=10)
    v += [linha for s in ("X1", "X2", "X3") for linha in b.vendas_constantes(s, 2, preco=50)]
    estoque = [b.estoque_linha("TOP", 200), b.estoque_linha("BAIXO", 2)] + [
        b.estoque_linha(s, 500) for s in ("X1", "X2", "X3")
    ]
    forn = [b.forn_linha(s) for s in ("TOP", "BAIXO", "X1", "X2", "X3")]
    res, _ = _rodar_ok(v, estoque, forn)
    ordem = list(res.resumo["sku"])
    assert ordem.index("TOP") < ordem.index("BAIXO")
    assert b.linha(res, "TOP")["classe_abc"] == "A"


def test_curva_a_com_um_so_fornecedor_ativo_gera_alerta_de_alternativo():
    res, _ = _rodar_ok(b.vendas_constantes("UNICO", 10, preco=300), [b.estoque_linha("UNICO", 100)],
                       [b.forn_linha("UNICO")])
    x = b.linha(res, "UNICO")
    assert x["classe_abc"] == "A"
    assert "alternativo" in " ".join(x["alertas"]).lower()


# --------------------------------------------------------------- previsão
def test_previsao_nunca_fica_abaixo_da_media_dos_ultimos_30_dias():
    # 53 dias a 2/dia e os últimos 7 a 10/dia: média 30 d = (23x2 + 7x10)/30 = 3,87.
    v = b.vendas_constantes("P1", 2, dias=90)
    for linha in v[-7:]:
        linha["quantidade"] = 10
    res, _ = _rodar_ok(v, [b.estoque_linha("P1", 100, 20)], [b.forn_linha("P1")])
    x = b.linha(res, "P1")
    assert x["velocidade_referencia"] >= (23 * 2 + 7 * 10) / 30 - 0.01
    assert x["media_30d"] == round((23 * 2 + 7 * 10) / 30, 4)


def test_alta_sustentada_usa_a_tendencia_como_piso():
    # Últimos 14 dias a 10/dia contra 2/dia antes: alta sustentada -> piso na média ponderada 7/14/30.
    v = b.vendas_constantes("P2", 2, dias=90)
    for linha in v[-14:]:
        linha["quantidade"] = 10
    res, _ = _rodar_ok(v, [b.estoque_linha("P2", 100, 20)], [b.forn_linha("P2")])
    x = b.linha(res, "P2")
    ponderada = (0.5 * 10 + 0.3 * 10 + 0.2 * (16 * 2 + 14 * 10) / 30)
    assert x["velocidade_referencia"] >= ponderada - 0.01


# --------------------------------------------------------------- data dos dados
@pendente
def test_relatorio_usa_a_data_da_ultima_venda_e_avisa_dados_velhos():
    import ai_report

    res, _ = _rodar_ok(b.vendas_constantes("R1", 5), [b.estoque_linha("R1", 100)], [b.forn_linha("R1")])
    payload = ai_report.montar_payload(res, pd.Timestamp("2026-12-15"))
    assert payload["data_referencia"] == "2026-10-31"
    assert payload["dias_desde_ultima_venda"] == 45
    assert any("desatualizad" in a.lower() for a in payload["alertas_dados"])


# --------------------------------------------------------------- margem por canal
def test_margem_liquida_usa_configuracao_de_taxas_por_canal(tmp_path, monkeypatch):
    # preço 100, custo 10, ML: comissão 16% + tarifa fixa R$6 + frete R$20 -> 100-16-6-20-10 = 48.
    config = tmp_path / "taxas.json"
    config.write_text(json.dumps({"Mercado Livre": {"comissao_percentual": 16, "tarifa_fixa": 6, "frete_unitario": 20}}))
    monkeypatch.setenv("ALFRED_TAXAS_CANAIS", str(config))
    res, _ = _rodar_ok(b.vendas_constantes("M1", 5), [b.estoque_linha("M1", 100)], [b.forn_linha("M1")])
    x = b.linha(res, "M1")
    assert abs(x["margem_estimada"] - 48) < 0.01
    assert x["margem_inclui_taxas"] is True
    assert abs(x["margem_bruta"] - 90) < 0.01


def test_sem_taxas_informadas_a_margem_e_marcada_como_bruta():
    res, _ = _rodar_ok(b.vendas_constantes("M2", 5), [b.estoque_linha("M2", 100)], [b.forn_linha("M2")])
    assert b.linha(res, "M2")["margem_inclui_taxas"] is False


def test_datas_fortes_dentro_do_horizonte_de_compra_aparecem_com_dias_restantes():
    import forecast
    from analysis import analisar_skus

    eventos = [forecast.EventoComercial(nome="Black Friday", regra="black_friday")]
    dados_res = analisar_skus(
        _vendas_df(b.vendas_constantes("E1", 5)), _estoque_df(), _fornecedores_df(), hoje=HOJE, eventos_comerciais=eventos
    )
    # Black Friday 2026 = 27/11; hoje 01/11 -> faltam 26 dias (dentro de lead time 15 + 30).
    assert {"nome": "Black Friday", "data": "2026-11-27", "dias_ate": 26} in dados_res.eventos_proximos


def _vendas_df(linhas):
    df = pd.DataFrame(linhas)
    df["data"] = pd.to_datetime(df["data"])
    return df


def _estoque_df():
    return pd.DataFrame([{"sku": "E1", "produto": "P", "estoque_atual": 100, "estoque_minimo": pd.NA,
                          "deposito": "Central", "categoria": "Geral"}])


def _fornecedores_df():
    return pd.DataFrame([{"sku": "E1", "fornecedor": "F", "lead_time_dias": 15, "lead_time_maximo_dias": 20,
                          "quantidade_minima_pedido": 10, "custo_unitario": 10.0, "ativo": True}])
