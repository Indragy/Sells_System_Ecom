"""Etapa 1: calculadora de cotação (src/cotacao.py), registro de modos
(src/modos/) e a ligação com o chat e a API."""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import pytest
from fastapi.testclient import TestClient

import cotacao
import ferramentas_modos
import modos
from modos.base import FERRAMENTAS_BASE, Modo


@pytest.fixture(autouse=True)
def _armazenamento_local(tmp_path, monkeypatch):
    monkeypatch.setenv("ALFRED_DIR_DADOS_LOCAIS", str(tmp_path))
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)


BARATO_COM_FRETE = {
    "nome": "A",
    "faixas": [{"quantidade_minima": 1, "preco_unitario": 10}, {"quantidade_minima": 100, "preco_unitario": 9}],
    "moq": 50,
    "frete_total": 100,
    "impostos_percentual": 10,
}
SEM_FRETE = {"nome": "B", "faixas": [{"quantidade_minima": 1, "preco_unitario": 11}], "moq": 10}


# ------------------------------------------------------------------ cálculo


def test_preco_da_faixa_pega_a_maior_faixa_alcancada():
    faixas = cotacao.normalizar_fornecedor(BARATO_COM_FRETE)["faixas"]
    assert cotacao.preco_da_faixa(faixas, 99) == 10
    assert cotacao.preco_da_faixa(faixas, 100) == 9


def test_custo_desembarcado_rateia_frete_e_aplica_imposto():
    f = cotacao.normalizar_fornecedor(BARATO_COM_FRETE)
    # 100 × 9 = 900; imposto 90; frete 100 -> 1.090 / 100
    assert cotacao.custo_unitario_em(f, 100) == pytest.approx(10.9)
    # 50 × 10 = 500; imposto 50; frete 100 -> 650 / 50
    assert cotacao.custo_unitario_em(f, 50) == pytest.approx(13.0)


def test_quantidade_otima_respeita_cobertura_maxima():
    # demanda 5/dia, cobertura máx 30 dias, estoque 0 -> teto 150 un.
    r = cotacao.calcular_cotacao([BARATO_COM_FRETE, SEM_FRETE], demanda_diaria=5, cobertura_maxima_dias=30)
    por_nome = {linha["fornecedor"]: linha for linha in r["comparacao"]}
    # A: entre 50, 100 e 150, a de 150 dilui mais o frete (1350+135+100)/150 = 10,567
    assert por_nome["A"]["quantidade"] == 150
    assert por_nome["A"]["custo_desembarcado_unitario"] == pytest.approx(10.5667, abs=1e-3)
    assert r["recomendacao"]["fornecedor"] == "A"
    # economia vs B (11,00) na quantidade de A
    assert r["economia_estimada"]["comparado_com"] == "B"
    assert r["economia_estimada"]["reais"] == pytest.approx((11 - 10.5667) * 150, abs=0.05)
    assert r["confianca"] in {"alta", "média"}
    assert r["premissas"] and r["fonte"]


def test_moq_acima_da_cobertura_gera_alerta_de_capital_parado():
    caro_moq = {"nome": "C", "faixas": [{"quantidade_minima": 1, "preco_unitario": 5}], "moq": 1000}
    r = cotacao.calcular_cotacao([caro_moq], demanda_diaria=5, cobertura_maxima_dias=30)
    linha = r["comparacao"][0]
    assert linha["quantidade"] == 1000
    assert "Capital parado" in linha["alerta_capital_parado"]
    # 1000 − 150 = 850 un. além do máximo × R$5
    assert linha["capital_parado_reais"] == pytest.approx(4250)


def test_sem_cobertura_maxima_usa_moq_e_avisa_lacuna():
    r = cotacao.calcular_cotacao([BARATO_COM_FRETE], demanda_diaria=5)
    assert r["comparacao"][0]["quantidade"] == 50
    assert any("cobertura máxima" in lacuna for lacuna in r["lacunas"])


def test_sem_demanda_avisa_e_baixa_confianca():
    r = cotacao.calcular_cotacao([BARATO_COM_FRETE], demanda_diaria=None)
    assert any("venda média diária" in lacuna for lacuna in r["lacunas"])
    assert r["comparacao"][0]["cobertura_dias"] is None
    assert r["confianca"] in {"média", "baixa"}


def test_estoque_ja_cobre_avisa_que_nao_precisa_comprar():
    r = cotacao.calcular_cotacao([SEM_FRETE], demanda_diaria=1, estoque_atual=100, cobertura_maxima_dias=30)
    assert any("não é preciso comprar" in lacuna for lacuna in r["lacunas"])


def test_quantidade_desejada_compara_todos_na_mesma_base():
    r = cotacao.calcular_cotacao([BARATO_COM_FRETE, SEM_FRETE], demanda_diaria=5, quantidade_desejada=20)
    por_nome = {linha["fornecedor"]: linha for linha in r["comparacao"]}
    assert por_nome["B"]["quantidade"] == 20
    assert por_nome["A"]["quantidade"] == 50  # sobe até o MOQ


@pytest.mark.parametrize(
    "fornecedor",
    [
        {"nome": "", "faixas": [{"preco_unitario": 1}]},
        {"nome": "X", "faixas": []},
        {"nome": "X", "faixas": [{"preco_unitario": -1}]},
        {"nome": "X", "faixas": [{"preco_unitario": 1}], "frete_total": "abc"},
    ],
)
def test_entrada_invalida_e_recusada_com_mensagem(fornecedor):
    with pytest.raises(cotacao.CotacaoInvalida):
        cotacao.calcular_cotacao([fornecedor], demanda_diaria=1)


def test_importar_csv_com_ponto_e_virgula_e_decimal_brasileiro():
    texto = (
        "fornecedor;quantidade_minima_faixa;preco_unitario;moq;frete_total\n"
        "Alfa;1;10,50;20;150\n"
        "Alfa;100;9,90;;\n"
        "Beta;1;11;10;0\n"
        "Gama;1;abc;1;0\n"
    )
    fornecedores, erros = cotacao.importar_cotacoes(texto)
    por_nome = {f["nome"]: f for f in fornecedores}
    assert set(por_nome) == {"Alfa", "Beta"}
    assert [f["preco_unitario"] for f in por_nome["Alfa"]["faixas"]] == [10.5, 9.9]
    assert por_nome["Alfa"]["moq"] == 20 and por_nome["Alfa"]["frete_total"] == 150
    assert erros and "Linha 5" in erros[0]


def test_importar_tabela_colada_e_cabecalho_errado():
    fornecedores, erros = cotacao.importar_cotacoes("fornecedor\tpreco_unitario\nDelta\t7\n")
    assert fornecedores[0]["nome"] == "Delta" and not erros
    _, erros = cotacao.importar_cotacoes("nome,valor\nX,1\n")
    assert "Faltam as colunas" in erros[0]
    assert cotacao.importar_cotacoes("")[1]


# ------------------------------------------------------------------ modos


def test_registro_tem_economico_como_padrao_e_cai_nele_com_id_desconhecido():
    assert modos.obter(None).id == "economico"
    assert modos.obter("nao-existe").id == "economico"
    assert "calcular_cotacao" in modos.obter("economico").ferramentas_permitidas()
    assert set(FERRAMENTAS_BASE) <= set(modos.obter("economico").ferramentas_permitidas())


def test_registrar_modo_novo_e_so_criar_e_registrar(monkeypatch):
    from modos import registro

    monkeypatch.setattr(registro, "_MODOS", dict(registro._MODOS))
    modos.registrar(Modo(id="teste", nome="Teste", descricao="d", objetivo="o", prompt_sistema="p"))
    assert modos.obter("teste").nome == "Teste"
    with pytest.raises(ValueError):
        modos.registrar(Modo(id="teste", nome="x", descricao="d", objetivo="o", prompt_sistema="p"))
    assert "MODO ATIVO: Teste" in modos.prompt_do_modo(modos.obter("teste"))


def test_pontuacao_economica_prefere_menor_custo():
    m = modos.obter("economico")
    assert m.pontuar({"custo_desembarcado_unitario": 9}, {}) > m.pontuar({"custo_desembarcado_unitario": 10}, {})


def test_ferramenta_de_cotacao_usa_demanda_e_estoque_do_sku_da_analise():
    payload = {"skus": [{"sku": "SKU1", "previsao_demanda_diaria": 5, "posicao_estoque": 0}]}
    texto = ferramentas_modos.executar(
        "calcular_cotacao", {"fornecedores": [SEM_FRETE], "sku": "sku1"}, payload, "empresa-x"
    )
    resultado = json.loads(texto)
    assert resultado["comparacao"][0]["cobertura_dias"] == pytest.approx(2.0)  # 10 un. / 5 por dia
    assert "SKU1" in resultado["fonte"]


def test_ferramenta_com_dado_errado_devolve_texto_para_a_ia_perguntar():
    texto = ferramentas_modos.executar("calcular_cotacao", {"fornecedores": []}, None, "e")
    assert texto.startswith("Não consegui calcular")
    assert ferramentas_modos.executar("ferramenta_base_qualquer", {}, None, "e") is None


def test_chat_envia_prompt_e_ferramentas_do_modo_a_ia(monkeypatch):
    import ai_report

    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake")
    capturado = {}

    class _Bloco:
        type = "text"
        text = "===GERAR_DOCUMENTOS===\nnao\n===CONSULTAR_HISTORICO===\nnenhum\n===REPLY===\nOk."

    class _Resposta:
        content = [_Bloco()]
        stop_reason = "end_turn"
        usage = None

    class _Messages:
        def create(self, **kwargs):
            capturado.update(kwargs)
            return _Resposta()

    class _Cliente:
        messages = _Messages()

    monkeypatch.setattr(ai_report, "_criar_cliente", lambda *a, **k: _Cliente())
    ai_report.gerar_resposta_chat("oi", None, False, modo="economico")
    nomes = {f["name"] for f in capturado["tools"]}
    assert "calcular_cotacao" in nomes and "ajustar_teto_orcamento" in nomes
    assert "Alfred Econômico" in capturado["system"][-1]["text"]


def test_api_lista_modos_e_calcula_cotacao():
    from index import app

    cliente = TestClient(app)
    r = cliente.get("/api/modos").json()
    assert r["padrao"] == "economico" and any(m["id"] == "economico" for m in r["modos"])
    r = cliente.post("/api/cotacao", json={"fornecedores": [BARATO_COM_FRETE, SEM_FRETE], "demanda_diaria": 5})
    assert r.status_code == 200 and r.json()["recomendacao"]["fornecedor"]
    r = cliente.post("/api/cotacao", json={"fornecedores": []})
    assert r.status_code == 422
    r = cliente.post("/api/cotacao/importar", json={"texto": "fornecedor,preco_unitario\nZ,3\n"})
    assert r.json()["fornecedores"][0]["nome"] == "Z"


# ------------------------------------------------------------------ prazos e fornecedores salvos

BARATO_LENTO = {"nome": "Lento", "faixas": [{"quantidade_minima": 1, "preco_unitario": 9}], "prazo_entrega_dias": 30}
CARO_RAPIDO = {"nome": "Rápido", "faixas": [{"quantidade_minima": 1, "preco_unitario": 10}], "prazo_entrega_dias": 5}


def test_quem_chega_antes_de_o_estoque_acabar_vence_o_mais_barato_que_atrasa():
    # 100 un. em estoque vendendo 10/dia: o estoque dura 10 dias.
    r = cotacao.calcular_cotacao([BARATO_LENTO, CARO_RAPIDO], demanda_diaria=10, estoque_atual=100)
    assert r["recomendacao"]["fornecedor"] == "Rápido"
    assert "a mais" in r["recomendacao"]["motivo"]
    lento = next(linha for linha in r["comparacao"] if linha["fornecedor"] == "Lento")
    assert lento["chega_a_tempo"] is False and "20 dias sem produto" in lento["alerta_ruptura"]
    assert r["economia_estimada"] is None


def test_se_nenhum_chega_a_tempo_fica_o_mais_barato_com_alerta():
    r = cotacao.calcular_cotacao([BARATO_LENTO, CARO_RAPIDO], demanda_diaria=10, estoque_atual=0)
    assert r["recomendacao"]["fornecedor"] == "Lento"
    assert r["recomendacao"]["alerta_ruptura"] and "nenhum fornecedor" in r["recomendacao"]["motivo"]


def test_prazo_de_pagamento_vira_desconto_pelo_custo_de_capital():
    a_vista = {"nome": "À vista", "faixas": [{"quantidade_minima": 1, "preco_unitario": 10}]}
    a_prazo = {
        "nome": "90 dias",
        "faixas": [{"quantidade_minima": 1, "preco_unitario": 10.2}],
        "prazo_pagamento_dias": 90,
    }
    sem_juros = cotacao.calcular_cotacao([a_vista, a_prazo], demanda_diaria=None)
    assert sem_juros["recomendacao"]["fornecedor"] == "À vista"
    assert any("custo de capital" in lacuna for lacuna in sem_juros["lacunas"])
    com_juros = cotacao.calcular_cotacao([a_vista, a_prazo], demanda_diaria=None, custo_capital_mensal_percentual=2)
    assert com_juros["recomendacao"]["fornecedor"] == "90 dias"
    assert com_juros["recomendacao"]["custo_efetivo_unitario"] == pytest.approx(10.2 / 1.02**3, abs=1e-4)


def test_chat_usa_os_fornecedores_salvos_na_tela():
    sem = ferramentas_modos.executar("calcular_cotacao", {}, None, "empresa-y")
    assert sem.startswith("Não consegui calcular") and "salvos" in sem
    cotacao.salvar_fornecedores("empresa-y", [BARATO_COM_FRETE, SEM_FRETE])
    resultado = json.loads(ferramentas_modos.executar("calcular_cotacao", {}, None, "empresa-y"))
    assert {linha["fornecedor"] for linha in resultado["comparacao"]} == {"A", "B"}
    assert "salvos" in resultado["fonte"]
    # outra empresa não vê a lista
    assert ferramentas_modos.executar("calcular_cotacao", {}, None, "empresa-z").startswith("Não consegui")


def test_api_salva_e_devolve_os_fornecedores():
    from index import app

    cliente = TestClient(app)
    assert cliente.get("/api/cotacao/fornecedores").json() == {"fornecedores": []}
    r = cliente.put("/api/cotacao/fornecedores", json={"fornecedores": [SEM_FRETE]})
    assert r.status_code == 200 and r.json()["fornecedores"][0]["nome"] == "B"
    assert cliente.get("/api/cotacao/fornecedores").json()["fornecedores"][0]["moq"] == 10
    assert cliente.put("/api/cotacao/fornecedores", json={"fornecedores": [{"nome": ""}]}).status_code == 422
