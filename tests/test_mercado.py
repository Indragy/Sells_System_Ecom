"""Etapa 3: modo Análise Completa — conectores plugáveis (sem rede, com
transporte falso), pipeline, cruzamento com a margem real, rascunhos e API."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import pytest
from fastapi.testclient import TestClient

import ferramentas_modos
import modos
import parametros_financeiros as pf
from fontes.marketplaces.base import Resposta
from mercado import conectores, conteudo, pipeline

VARIAVEIS = (
    "ALFRED_ML_ACCESS_TOKEN",
    "ALFRED_META_AD_LIBRARY_TOKEN",
    "ALFRED_FONTE_SHOPEE_URL",
    "ALFRED_FONTE_SHOPEE_CHAVE",
    "ALFRED_FONTE_TIKTOK_TENDENCIAS_URL",
    "ALFRED_FONTE_TIKTOK_TENDENCIAS_CHAVE",
)


@pytest.fixture(autouse=True)
def _ambiente(tmp_path, monkeypatch):
    monkeypatch.setenv("ALFRED_DIR_DADOS_LOCAIS", str(tmp_path))
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    for variavel in VARIAVEIS + ("ALFRED_FONTE_TIKTOK_CREATIVE_CENTER_URL", "ALFRED_FONTE_INSTAGRAM_TENDENCIAS_URL"):
        monkeypatch.delenv(variavel, raising=False)


def _parametros():
    p = pf.padrao()
    p["canais"]["Shopee"].update(
        {
            "comissao_percentual": 20,
            "taxa_fixa_pedido": 4,
            "frete_subsidiado": 0,
            "imposto_venda_percentual": 6,
            "embalagem": 1,
            "cac": 0,
            "provisao_devolucao_percentual": 0,
            "prazo_repasse_dias": 14,
        }
    )
    p["limites"]["margem_minima_percentual"] = 15
    return pf.validar(p)


def _transporte(respostas: dict[str, object], chamadas: list):
    def transporte(metodo, url, params, cabecalhos, corpo):
        chamadas.append({"url": url, "params": params, "cabecalhos": cabecalhos})
        for trecho, resposta in respostas.items():
            if trecho in url:
                return Resposta(200, {}, resposta)
        return Resposta(503, {}, {"erro": "fora"})

    return transporte


def _conectores_com(transporte):
    lista = conectores.conectores_padrao()
    for c in lista:
        c.transporte = transporte
    return lista


ML = {
    "results": [
        {"title": "Garrafa A", "price": 80, "sold_quantity": 500, "permalink": "https://ml/a"},
        {"title": "Garrafa B", "price": 100, "sold_quantity": 300, "permalink": "https://ml/b"},
        {"title": "Garrafa C", "price": 120, "permalink": "https://ml/c"},
    ]
}
TENDENCIAS = {
    "itens": [{"titulo": "#garrafa", "pontuacao_tendencia": 80}, {"titulo": "#agua", "pontuacao_tendencia": 60}]
}


def test_sem_nenhuma_fonte_o_pipeline_avisa_e_segue(monkeypatch):
    r = pipeline.analisar_mercado(
        [{"termo": "garrafa", "custo_desembarcado_unitario": 30, "preco_venda": 100, "canal": "Shopee"}],
        _parametros(),
    )
    assert len(r["avisos"]) == len(conectores.conectores_padrao())
    assert r["confianca"] == "baixa"
    op = r["oportunidades"][0]
    assert op["indicadores"]["anuncios_concorrentes"] == 0
    # viabilidade sai pelo preço do usuário mesmo sem fonte, mas sem mercado não diz "vale entrar"
    assert op["viabilidade"]["calculada"] and op["viabilidade"]["origem_preco"] == "informado pelo usuário"
    assert "sem dados de mercado" in op["veredito"]


def test_pipeline_cruza_concorrencia_tendencia_e_margem(monkeypatch):
    for v in ("ALFRED_ML_ACCESS_TOKEN", "ALFRED_FONTE_TIKTOK_TENDENCIAS_URL", "ALFRED_FONTE_TIKTOK_TENDENCIAS_CHAVE"):
        monkeypatch.setenv(v, "https://fonte.exemplo/tendencias" if v.endswith("_URL") else "segredo")
    chamadas: list = []
    lista = _conectores_com(_transporte({"mercadolibre": ML, "fonte.exemplo": TENDENCIAS}, chamadas))
    r = pipeline.analisar_mercado(
        [{"termo": "garrafa", "custo_desembarcado_unitario": 30, "canal": "Shopee"}], _parametros(), lista
    )
    op = r["oportunidades"][0]
    ind = op["indicadores"]
    assert ind["anuncios_concorrentes"] == 3 and ind["preco_mediano_mercado"] == 100
    assert ind["vendas_estimadas_total"] == 800 and ind["tendencia_media"] == 70
    # margem ao preço mediano 100: 100 − 30 − 31 = 39%
    assert op["viabilidade"]["origem_preco"] == "mediana dos concorrentes"
    assert op["viabilidade"]["lucro"]["margem_percentual"] == pytest.approx(39)
    assert op["viabilidade"]["atinge_margem_minima"] is True
    # score = média(tendência 70, margem 39/30 -> 100) = 85
    assert op["score"] == pytest.approx(85)
    assert op["veredito"] == "vale entrar"
    assert all(e["fonte"] and e["data_coleta"] for e in op["evidencias"]["concorrencia"])
    # o token vai no cabeçalho, nunca na URL
    ml = next(c for c in chamadas if "mercadolibre" in c["url"])
    assert ml["cabecalhos"]["Authorization"] == "Bearer segredo" and "segredo" not in json.dumps(ml["params"])


def test_fonte_que_falha_vira_aviso(monkeypatch):
    monkeypatch.setenv("ALFRED_ML_ACCESS_TOKEN", "t")
    lista = _conectores_com(_transporte({}, []))
    r = pipeline.analisar_mercado([{"termo": "x"}], _parametros(), lista)
    assert any("falhou" in aviso for aviso in r["avisos"])
    assert r["oportunidades"][0]["veredito"].startswith("indefinido")


def test_margem_abaixo_do_minimo_diz_que_nao_vale():
    r = pipeline.analisar_mercado(
        [{"termo": "caro", "custo_desembarcado_unitario": 60, "preco_venda": 100, "canal": "Shopee"}], _parametros()
    )
    assert r["oportunidades"][0]["veredito"].startswith("não vale entrar")


def test_pipeline_recusa_lista_vazia():
    with pytest.raises(ValueError):
        pipeline.analisar_mercado([{"termo": " "}], _parametros())


def test_conectores_nao_raspam_nada_e_dizem_o_que_configurar():
    for c in conectores.conectores_padrao():
        s = c.status()
        assert s["variaveis"] and s["como_obter"] and s["modulo"] in conectores.MODULOS
        assert "scrap" not in s["fonte"].lower()


def test_rascunhos_gerados_salvos_e_apagados_sem_publicar():
    gerados = conteudo.gerar_rascunhos("Garrafa térmica", "quem treina", "mantém gelado 24 h")
    assert {r["tipo"] for r in gerados} == {"roteiro", "ideia_criativo"}
    assert all("R$" not in r["texto"] for r in gerados)
    salvos = conteudo.salvar("e1", gerados, produto="Garrafa térmica", origem="teste")
    assert all(r["status"] == "rascunho" for r in salvos)
    assert len(conteudo.listar("e1")) == 6 and conteudo.listar("e2") == []
    assert conteudo.apagar("e1", salvos[0]["id"]) and not conteudo.apagar("e1", "nao-existe")
    with pytest.raises(ValueError):
        conteudo.gerar_rascunhos("")


def test_modo_analise_completa_registrado_e_ferramentas_no_chat():
    m = modos.obter("analise_completa")
    assert {"analisar_mercado", "salvar_rascunho_conteudo"} <= set(m.ferramentas_permitidas())
    texto = ferramentas_modos.executar(
        "salvar_rascunho_conteudo", {"produto": "Copo", "texto": "Roteiro: ..."}, None, "e3"
    )
    assert json.loads(texto)["publicado"] is False and conteudo.listar("e3")[0]["origem"] == "escrito pela IA no chat"
    rel = json.loads(ferramentas_modos.executar("analisar_mercado", {"itens": [{"termo": "copo"}]}, None, "e3"))
    assert "fontes" not in rel and rel["avisos"]


def test_api_mercado_e_rascunhos():
    from index import app

    cliente = TestClient(app)
    fontes = cliente.get("/api/mercado/fontes").json()["fontes"]
    assert any(f["id"] == "meta_ad_library" for f in fontes)
    r = cliente.post("/api/mercado/analise", json={"itens": [{"termo": "garrafa"}]})
    assert r.status_code == 200 and r.json()["oportunidades"][0]["termo"] == "garrafa"
    assert cliente.post("/api/mercado/analise", json={"itens": []}).status_code == 422
    r = cliente.post("/api/rascunhos", json={"produto": "Garrafa"})
    assert r.status_code == 200 and len(r.json()["rascunhos"]) == 6
    lista = cliente.get("/api/rascunhos").json()["rascunhos"]
    assert cliente.delete(f"/api/rascunhos/{lista[0]['id']}").status_code == 200
    assert cliente.delete("/api/rascunhos/nao-existe").status_code == 404
