"""Etapa 2: modo Lucro Máximo (src/lucro_maximo.py) — métricas, cenários,
bloqueios, ajustes, ranking com pesos, ferramentas do chat e API."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import pytest
from fastapi.testclient import TestClient

import ferramentas_modos
import lucro_maximo as lm
import modos
import parametros_financeiros as pf


@pytest.fixture(autouse=True)
def _armazenamento_local(tmp_path, monkeypatch):
    monkeypatch.setenv("ALFRED_DIR_DADOS_LOCAIS", str(tmp_path))
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)


def _parametros(**limites):
    p = pf.padrao()
    p["canais"]["Shopee"] = {
        "comissao_percentual": 20,
        "taxa_fixa_pedido": 4,
        "frete_subsidiado": 0,
        "imposto_venda_percentual": 6,
        "embalagem": 1,
        "cac": 0,
        "provisao_devolucao_percentual": 0,
        "prazo_repasse_dias": 14,
    }
    p["caixa"] = {"caixa_atual": 5000, "despesas_fixas_semanais": 0}
    p["limites"] = {
        "margem_minima_percentual": 10,
        "payback_maximo_dias": 90,
        "caixa_minimo": 0,
        "cobertura_maxima_dias": 60,
    }
    p["limites"].update(limites)
    return pf.validar(p)


PRODUTO = {
    "sku": "A1",
    "produto": "Garrafa",
    "canal": "Shopee",
    "preco_venda": 100,
    "custo_desembarcado_unitario": 40,
    "quantidade": 100,
    "demanda_diaria": 5,
    "estoque_atual": 0,
    "lead_time_dias": 10,
    "prazo_pagamento_dias": 0,
}


def test_produto_bom_e_aprovavel_com_conta_completa():
    a = lm.avaliar_produto(PRODUTO, _parametros())
    # preço 100: comissão 20 + fixa 4 + imposto 6 + emb 1 = 31; lucro 100 − 40 − 31 = 29
    assert a["lucro"]["lucro_unitario"] == pytest.approx(29)
    assert a["margem_percentual"] == pytest.approx(29)
    assert a["roi_percentual"] == pytest.approx(72.5)
    # investimento 4.000; receita líquida 69/un. -> 58 un. -> 12 dias vendendo; 10 + 12 + 14 = 36
    assert a["payback_dias"] == 36
    assert a["decisao"] == "aprovavel" and not a["bloqueios"] and not a["ajustes_sugeridos"]
    assert set(a["projecao"]) == {"conservador", "base", "otimista"}
    assert len(a["projecao"]["base"]) == lm.SEMANAS_PROJECAO
    assert a["premissas"] and a["fonte"] and a["confianca"] == "alta"


def test_margem_abaixo_do_minimo_bloqueia_e_sugere_preco_e_custo():
    a = lm.avaliar_produto(PRODUTO, _parametros(margem_minima_percentual=40))
    assert a["decisao"] == "bloqueado"
    assert "margem" in a["bloqueios"][0]
    # preço mínimo = (40 + 5) / (1 − 0,26 − 0,40) = 132,35
    assert any("R$ 132,35" in ajuste.replace(".", ",") or "132.35" in ajuste for ajuste in a["ajustes_sugeridos"])
    # custo máximo = 100 × 0,34 − 5 = 29
    assert any("29.00" in ajuste or "29,00" in ajuste for ajuste in a["ajustes_sugeridos"])


def test_payback_acima_do_limite_bloqueia():
    a = lm.avaliar_produto(PRODUTO, _parametros(payback_maximo_dias=20))
    assert a["decisao"] == "bloqueado" and "payback" in a["bloqueios"][0]


def test_lote_que_nunca_se_paga_bloqueia():
    # preço 5: comissão 1 + fixa 4 + imposto 0,30 + emb 1 > 5 -> cada venda dá prejuízo
    caro = {**PRODUTO, "preco_venda": 5}
    a = lm.avaliar_produto(caro, _parametros())
    assert any("não se paga" in b for b in a["bloqueios"])


def test_caixa_negativo_bloqueia_e_calcula_quantidade_maxima():
    p = _parametros()
    p["caixa"]["caixa_atual"] = 1000
    a = lm.avaliar_produto(PRODUTO, p)
    assert a["decisao"] == "bloqueado"
    assert any("caixa" in b for b in a["bloqueios"])
    ajuste = next(aj for aj in a["ajustes_sugeridos"] if "no máximo" in aj)
    quantidade_max = int(ajuste.split("no máximo ")[1].split(" ")[0])
    # 25 un. × R$ 40 = R$ 1.000 é o máximo que o caixa de 1.000 paga à vista
    assert quantidade_max == 25


def test_lacunas_quando_parametros_vazios():
    a = lm.avaliar_produto(PRODUTO, pf.padrao())
    assert a["confianca"] == "baixa"
    assert any("margem mínima" in lacuna for lacuna in a["lacunas"])
    assert any("comissao_percentual" in lacuna for lacuna in a["lacunas"])


def test_cenarios_usam_previsao_da_analise_quando_existe():
    # lote grande para o estoque não acabar antes de os cenários se diferenciarem
    produto = {**PRODUTO, "quantidade": 1000, "demanda_diaria_pessimista": 1, "demanda_diaria_otimista": 9}
    a = lm.avaliar_produto(produto, _parametros())
    vendido = {c: sum(s["unidades_vendidas"] for s in sem) for c, sem in a["projecao"].items()}
    assert vendido["conservador"] < vendido["base"] < vendido["otimista"]
    assert any("P10/P90" in premissa for premissa in a["premissas"])


@pytest.mark.parametrize("campo", ["canal", "preco_venda", "quantidade"])
def test_dado_obrigatorio_faltando_e_recusado(campo):
    with pytest.raises(lm.ProdutoInvalido):
        lm.avaliar_produto({**PRODUTO, campo: None}, _parametros())


def test_ranking_usa_pesos_e_manda_bloqueado_para_o_fim():
    parametros = _parametros()
    bom = {**PRODUTO, "sku": "BOM"}
    medio = {**PRODUTO, "sku": "MEDIO", "preco_venda": 80}
    ruim = {**PRODUTO, "sku": "RUIM", "preco_venda": 45}  # margem negativa: bloqueado
    r = lm.avaliar_e_ranquear([ruim, medio, bom], parametros)
    assert [a["sku"] for a in r["ranking"]] == ["BOM", "MEDIO", "RUIM"]
    assert r["ranking"][0]["score"] == pytest.approx(100)
    assert [a["posicao"] for a in r["ranking"]] == [1, 2, 3]
    # Só pesando payback (empate entre BOM e MEDIO? não: BOM se paga antes)
    parametros["pesos_score"] = {"margem": 0, "roi": 0, "giro": 0, "payback": 1, "caixa": 0}
    r = lm.avaliar_e_ranquear([medio, bom], parametros)
    assert r["ranking"][0]["sku"] == "BOM"


def test_ranking_junta_erros_sem_derrubar_os_validos():
    r = lm.avaliar_e_ranquear([PRODUTO, {**PRODUTO, "preco_venda": None}], _parametros())
    assert len(r["ranking"]) == 1 and r["erros"]


def test_modo_lucro_registrado_com_suas_ferramentas():
    m = modos.obter("lucro_maximo")
    assert {"ranquear_produtos", "avaliar_compra"} <= set(m.ferramentas_permitidas())
    assert m.pontuar({"decisao": "bloqueado", "score": 99}, {}) < m.pontuar({"decisao": "aprovavel", "score": 1}, {})


def test_ferramenta_de_ranking_usa_skus_da_analise(tmp_path):
    pf.salvar("e1", _parametros())
    payload = {
        "skus": [
            {
                "sku": "X",
                "produto": "Copo",
                "preco_venda_medio": 100,
                "custo_total_unitario": 40,
                "quantidade_sugerida": 50,
                "previsao_demanda_diaria": 5,
                "posicao_estoque": 0,
                "lead_time_dias": 7,
            },
            {"sku": "Y", "quantidade_sugerida": 0},
        ]
    }
    resultado = json.loads(ferramentas_modos.executar("ranquear_produtos", {"canal": "Shopee"}, payload, "e1"))
    assert [a["sku"] for a in resultado["ranking"]] == ["X"]
    assert "projecao" not in resultado["ranking"][0]  # a IA lê só o resumo
    vazio = json.loads(ferramentas_modos.executar("ranquear_produtos", {"canal": "Shopee"}, None, "e1"))
    assert vazio["ranking"] == [] and "aviso" in vazio


def test_ferramenta_avaliar_compra_pede_dado_que_falta():
    texto = ferramentas_modos.executar("avaliar_compra", {"canal": "Shopee"}, None, "e1")
    assert texto.startswith("Não consegui calcular")


def test_api_ranking_com_produtos_e_sem_nada():
    from index import app

    cliente = TestClient(app)
    p = cliente.get("/api/parametros").json()
    p["canais"]["Shopee"]["comissao_percentual"] = 20
    cliente.put("/api/parametros", json=p)
    r = cliente.post("/api/lucro/ranking", json={"canal": "Shopee", "produtos": [PRODUTO]})
    assert r.status_code == 200
    assert r.json()["ranking"][0]["sku"] == "A1"
    assert r.json()["ranking"][0]["projecao_sem_compra"]
    # análise com assinatura inválida é ignorada
    r = cliente.post("/api/lucro/ranking", json={"canal": "Shopee", "analysis_context": {"skus": []}})
    assert r.status_code == 422
