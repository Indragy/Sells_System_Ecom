"""Fechamento do ciclo (sugestão × decisão × realidade), painel de
aprendizado e exportação (JSONL/CSV) — funções puras de src/decisoes.py e
os endpoints, inclusive com o banco indisponível."""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

from fastapi.testclient import TestClient  # noqa: E402

import decisoes  # noqa: E402
from decisoes import (  # noqa: E402
    calcular_resultados,
    exportar_csv,
    exportar_jsonl,
    montar_dataset,
    painel_aprendizado,
)


def _decisao(id_, sku, decisao="aceitou", categoria="Eletrônicos", sugerida=100, final=None, motivos=(),
             confianca="alta", previsao=60.0, dias_prev=30, data="2026-10-01"):
    return {
        "id": id_, "tenant_id": "padrao", "analise_id": "a1", "data_referencia": data, "sku": sku,
        "categoria": categoria, "decisao": decisao, "quantidade_sugerida": sugerida,
        "quantidade_final": sugerida if final is None else final, "fornecedor_sugerido": "F",
        "fornecedor_final": "F", "motivos": list(motivos), "urgencia": "Atenção", "comentario": None,
        "versao_alfred": "abc", "versao_metodo_previsao": "previsao-v1",
        "contexto": {"previsao_periodo": previsao, "previsao_periodo_dias": dias_prev,
                     "confianca_previsao": confianca, "produto": f"Produto {sku}",
                     "justificativa_previsao": "demanda base 2,0/dia"},
    }


def _vendas(linhas):
    df = pd.DataFrame(linhas, columns=["data", "sku", "quantidade", "em_ruptura"])
    df["data"] = pd.to_datetime(df["data"])
    df["em_ruptura"] = df["em_ruptura"].astype("boolean")
    return df


# ---------------------------------------------------------------------------
# Fechamento do ciclo
# ---------------------------------------------------------------------------


def test_resultados_vendeu_rompeu_sobrou_e_sem_dado():
    decs = pd.DataFrame([_decisao("d1", "A"), _decisao("d2", "B"), _decisao("d3", "C"), _decisao("d4", "D")])
    vendas = _vendas([
        ("2026-10-02", "A", 20, False), ("2026-10-05", "A", 20, False),   # A: vendeu 40, estoque final 30
        ("2026-10-02", "B", 10, False), ("2026-10-08", "B", 0, True),     # B: 1 dia de ruptura
        ("2026-10-03", "C", 2, False),                                     # C: vendeu 2, sobra 500
        ("2026-10-10", "D", 5, False),                                     # D: fora da planilha de estoque
        ("2026-09-20", "A", 999, False),                                   # antes da decisão: fora
    ])
    estoque = pd.DataFrame({"sku": ["A", "B", "C"], "estoque_atual": [30, 4, 500]})
    resultados = {r["decisao_id"]: r for r in calcular_resultados(decs, vendas, estoque, pd.Timestamp("2026-10-11"))}
    a = resultados["d1"]
    assert a["dias"] == 10 and a["vendido"] == 40 and a["resultado"] == "vendeu"
    assert a["previsto_no_periodo"] == pytest.approx(20.0)  # 60/30 × 10
    assert a["erro_previsao_relativo"] == pytest.approx(-0.5)
    assert resultados["d2"]["resultado"] == "rompeu" and resultados["d2"]["dias_ruptura"] == 1
    assert resultados["d3"]["resultado"] == "sobrou"
    assert resultados["d4"]["resultado"] == "sem_dado"


def test_estoque_zerado_depois_de_vender_e_ruptura():
    decs = pd.DataFrame([_decisao("d1", "A")])
    vendas = _vendas([("2026-10-02", "A", 8, False)])
    r = calcular_resultados(decs, vendas, pd.DataFrame({"sku": ["A"], "estoque_atual": [0]}), "2026-10-11")[0]
    assert r["resultado"] == "rompeu"


def test_sem_venda_e_com_estoque_e_sobra_e_erro_indefinido():
    decs = pd.DataFrame([_decisao("d1", "A")])
    vendas = _vendas([("2026-10-02", "Z", 8, False)])
    r = calcular_resultados(decs, vendas, pd.DataFrame({"sku": ["A"], "estoque_atual": [10]}), "2026-10-11")[0]
    assert r["vendido"] == 0 and r["resultado"] == "sobrou" and r["erro_previsao_relativo"] is None


def test_periodo_que_ainda_nao_comecou_e_ignorado():
    decs = pd.DataFrame([_decisao("d1", "A", data="2026-10-20")])
    assert calcular_resultados(decs, _vendas([("2026-10-02", "A", 1, False)]),
                               pd.DataFrame({"sku": ["A"], "estoque_atual": [1]}), "2026-10-11") == []


# ---------------------------------------------------------------------------
# Painel de aprendizado
# ---------------------------------------------------------------------------


def _decisoes_painel():
    linhas = []
    # Eletrônicos: 6 decisões, 4 correções por demanda diferente (previsão alta demais).
    for i in range(4):
        linhas.append(_decisao(f"e{i}", f"E{i}", "ajustou", final=50, motivos=["demanda_diferente_da_prevista"], confianca="baixa"))
    linhas += [_decisao("e4", "E4", confianca="baixa"), _decisao("e5", "E5")]
    # Casa: 5 decisões, todas aceitas.
    linhas += [_decisao(f"c{i}", f"C{i}", categoria="Casa") for i in range(5)]
    # Moda: 5 decisões, 3 recusas por prazo.
    linhas += [_decisao(f"m{i}", f"M{i}", "recusou", categoria="Moda", motivos=["prazo"], final=0) for i in range(3)]
    linhas += [_decisao(f"m{i}", f"M{i}", "adiou", categoria="Moda") for i in range(3, 5)]
    return pd.DataFrame(linhas)


def test_painel_taxas_por_decisao_categoria_motivo_e_confianca():
    p = painel_aprendizado(_decisoes_painel())
    assert p["total_decisoes"] == 16
    assert p["por_decisao"] == {"aceitou": 7, "ajustou": 4, "recusou": 3, "adiou": 2}
    assert p["taxa_aceitacao"] == pytest.approx(7 / 16, abs=1e-4)
    assert p["taxa_correcao"] == pytest.approx(7 / 16, abs=1e-4)  # adiar não é correção
    cats = {c["categoria"]: c for c in p["por_categoria"]}
    assert cats["Eletrônicos"]["taxa_correcao"] == pytest.approx(4 / 6, abs=1e-4)
    assert cats["Eletrônicos"]["quantidade_final_sobre_sugerida_media"] == pytest.approx(0.5)
    assert cats["Casa"]["taxa_aceitacao"] == 1.0
    assert p["por_categoria"][0]["categoria"] == "Eletrônicos"  # onde mais corrige vem primeiro
    motivos = {m["motivo"]: m for m in p["por_motivo"]}
    assert motivos["demanda_diferente_da_prevista"]["vezes"] == 4
    assert motivos["prazo"]["categoria_mais_citada"] == "Moda"
    conf = {c["confianca"]: c for c in p["por_confianca"]}
    assert conf["baixa"]["taxa_correcao"] == pytest.approx(0.8)


def test_painel_sugere_onde_melhorar_com_numeros():
    resultados = pd.DataFrame([{"decisao_id": f"e{i}", "vendido": 30.0, "previsto_no_periodo": 60.0,
                                "resultado": "sobrou"} for i in range(4)])
    p = painel_aprendizado(_decisoes_painel(), resultados)
    texto = " ".join(p["sugestoes"])
    assert "Eletrônicos: o comprador corrige 67% das sugestões (6 decisões)" in texto
    assert "revisar a previsão desta categoria" in texto
    assert "superestimou em 100%" in texto  # (60 − 30) ÷ 30
    assert "50% da sugerida (o Alfred sugere demais)" in texto
    assert "Moda" in texto and "lead time/fornecedor" in texto
    assert "confiança BAIXA são corrigidas 80% das vezes (contra 27% nas de confiança alta)" in texto
    cats = {c["categoria"]: c for c in p["por_categoria"]}
    assert cats["Eletrônicos"]["wape_previsao_quando_corrigiu"] == pytest.approx(1.0)


def test_painel_vazio():
    assert painel_aprendizado(pd.DataFrame())["total_decisoes"] == 0


# ---------------------------------------------------------------------------
# Exportação
# ---------------------------------------------------------------------------


def test_dataset_jsonl_e_csv_para_avaliacao_e_rag():
    decs = pd.DataFrame([_decisao("d1", "A", "ajustou", final=40, motivos=["preco"])]).assign(decidido_por="u_x")
    res = pd.DataFrame([{"decisao_id": "d1", "periodo_inicio": "2026-10-01", "periodo_fim": "2026-10-11", "dias": 10,
                         "vendido": 35.0, "dias_ruptura": 0, "estoque_final": 12.0, "previsto_no_periodo": 20.0,
                         "erro_previsao_relativo": -0.43, "resultado": "vendeu"}])
    dataset = montar_dataset(decs, res)
    linha = json.loads(exportar_jsonl(dataset).decode().splitlines()[0])
    assert linha["decisao"] == {"tipo": "ajustou", "quantidade_final": 40, "fornecedor_final": "F",
                                "motivos": ["preco"], "comentario": None}
    assert linha["resultado"]["resultado"] == "vendeu"
    assert "decidido_por" not in json.dumps(linha)
    assert "O comprador ajustou (comprou 40 un.; motivo: Preço)" in linha["texto_rag"]
    assert "vendeu 35 un." in linha["texto_rag"]
    csv = pd.read_csv(io.BytesIO(exportar_csv(dataset)), encoding="utf-8-sig")
    assert csv.loc[0, "motivos"] == "preco" and csv.loc[0, "resultado"] == "vendeu"


# ---------------------------------------------------------------------------
# Endpoints (banco falso e banco indisponível)
# ---------------------------------------------------------------------------


class _BancoMemoria:
    """Supabase falso em memória (select/eq/range/upsert/execute)."""

    def __init__(self, decisoes_linhas, resultados_linhas=()):
        self.tabelas = {"decisoes_compra": list(decisoes_linhas), "resultados_decisao": list(resultados_linhas)}
        self.gravados = []

    def table(self, nome):
        self._tabela, self._op = nome, None
        return self

    def select(self, *_):
        self._op = "select"
        return self

    def eq(self, *_):
        return self

    def range(self, *_):
        return self

    def upsert(self, registros, on_conflict=None):
        self._op, self._dados = "upsert", registros
        return self

    def execute(self):
        if self._op == "upsert":
            self.gravados.append((self._tabela, self._dados))
            self.tabelas[self._tabela].extend(self._dados)
            return self
        self.data = list(self.tabelas[self._tabela])
        return self


@pytest.fixture
def cliente(monkeypatch):
    for var in ("APP_ACCESS_CODE", "SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY", "ANTHROPIC_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    from index import app

    return TestClient(app)


def _uploads_periodo():
    vendas = "data,sku,canal,quantidade,preco_unitario\n2026-10-02,A,Shopee,20,10\n2026-10-10,A,Shopee,20,10\n"
    estoque = "sku,produto,estoque_atual,estoque_minimo,deposito\nA,Produto A,30,0,C\n"
    return [("files", ("vendas.csv", vendas, "text/csv")), ("files", ("estoque.csv", estoque, "text/csv"))]


def test_fechar_ciclo_registra_so_as_decisoes_abertas(cliente, monkeypatch):
    banco = _BancoMemoria([_decisao("d1", "A"), _decisao("d2", "A")],
                          [{"decisao_id": "d2", "resultado": "vendeu"}])
    monkeypatch.setattr(decisoes, "_obter_client", lambda: banco)
    resposta = cliente.post("/api/decisoes/fechar-ciclo", files=_uploads_periodo())
    assert resposta.status_code == 200, resposta.text
    corpo = resposta.json()
    assert corpo == {"periodo_fim": "2026-10-11", "resultados_registrados": 1, "por_resultado": {"vendeu": 1}}
    tabela, gravados = banco.gravados[0]
    assert tabela == "resultados_decisao" and [g["decisao_id"] for g in gravados] == ["d1"]


def test_painel_e_exportacao_pelo_endpoint(cliente, monkeypatch):
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _BancoMemoria(_decisoes_painel().to_dict("records")))
    painel = cliente.get("/api/decisoes/painel").json()
    assert painel["total_decisoes"] == 16 and painel["sugestoes"]
    jsonl = cliente.get("/api/decisoes/exportar?formato=jsonl")
    assert jsonl.status_code == 200 and len(jsonl.text.splitlines()) == 16
    assert "decisoes_alfred.jsonl" in jsonl.headers["content-disposition"]
    assert cliente.get("/api/decisoes/exportar?formato=csv").status_code == 200
    assert cliente.get("/api/decisoes/exportar?formato=xml").status_code == 400


@pytest.mark.parametrize("rota, metodo", [("/api/decisoes/painel", "get"), ("/api/decisoes/exportar", "get"),
                                          ("/api/decisoes/fechar-ciclo", "post")])
def test_banco_indisponivel_responde_503_claro(cliente, monkeypatch, rota, metodo):
    class Quebrado(_BancoMemoria):
        def execute(self):
            raise TimeoutError("pausado")

    monkeypatch.setattr(decisoes, "_obter_client", lambda: Quebrado([]))
    if metodo == "get":
        resposta = cliente.get(rota)
    else:
        resposta = cliente.post(rota, files=_uploads_periodo())
    assert resposta.status_code == 503
    assert resposta.json()["banco_indisponivel"] is True
    assert "pausado ou fora do ar" in resposta.json()["erro"]


def test_sem_supabase_configurado_painel_avisa(cliente):
    resposta = cliente.get("/api/decisoes/painel")
    assert resposta.status_code == 503 and "não configurado" in resposta.json()["erro"]
