"""Memória por empresa: ensinado no chat, aprendido do histórico, isolado por
loja e citável no RAG. Só dados fictícios."""

from __future__ import annotations

import contextlib
import json
import sys
from pathlib import Path
from unittest import mock

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import auth  # noqa: E402
import ferramentas_modos  # noqa: E402
import fornecedores  # noqa: E402
import memoria_empresa as mem  # noqa: E402
import rag  # noqa: E402
from modos.base import FERRAMENTAS_BASE  # noqa: E402


@pytest.fixture(autouse=True)
def _isolado(tmp_path, monkeypatch):
    monkeypatch.setenv("ALFRED_DIR_DADOS_LOCAIS", str(tmp_path))
    monkeypatch.setenv("ALFRED_CHAVE_COFRE", "chave-de-teste-com-mais-de-32-caracteres-0001")
    for var in ("SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY", "ANTHROPIC_API_KEY", "APP_ACCESS_CODE"):
        monkeypatch.delenv(var, raising=False)


def test_ensinar_listar_esquecer_e_isolamento():
    f = mem.ensinar("loja-a", "  O frete real do fornecedor Alfa é R$ 4 por peça. ", "frete")
    assert f["n"] == 1 and f["texto"] == "O frete real do fornecedor Alfa é R$ 4 por peça."
    mem.ensinar("loja-a", "Prefiro o fornecedor Beta para capinhas.", "tema-inexistente")
    fatos = mem.listar("loja-a")
    assert [x["n"] for x in fatos] == [1, 2] and fatos[1]["tema"] == "outro"
    assert mem.listar("loja-b") == []
    assert mem.esquecer("loja-b", 1) is False  # outra loja não apaga
    assert mem.esquecer("loja-a", 1) is True
    assert mem.ensinar("loja-a", "Outro fato fictício.")["n"] == 3  # número nunca é reaproveitado


@pytest.mark.parametrize("texto", ["", "x" * (mem.MAX_CARACTERES + 1)])
def test_ensinar_recusa_texto_vazio_ou_longo(texto):
    with pytest.raises(mem.MemoriaInvalida):
        mem.ensinar("loja-a", texto)


def test_ensinar_recusa_duplicado_e_limite(monkeypatch):
    mem.ensinar("loja-a", "Fato fictício")
    with pytest.raises(mem.MemoriaInvalida):
        mem.ensinar("loja-a", "FATO FICTÍCIO")
    monkeypatch.setattr(mem, "MAX_FATOS", 1)
    with pytest.raises(mem.MemoriaInvalida):
        mem.ensinar("loja-a", "Mais um")


def test_aprende_lead_time_real_do_fornecedor_so_com_dado_suficiente():
    f = fornecedores.salvar_fornecedor("loja-a", {"nome": "Alfa Fictícia"})
    fornecedores.registrar_ocorrencia(
        "loja-a", f["id"], {"preco_unitario": 10, "lead_time_prometido_dias": 10, "lead_time_real_dias": 12}
    )
    assert mem.listar("loja-a") == []  # 1 entrega não basta
    fornecedores.registrar_ocorrencia(
        "loja-a", f["id"], {"preco_unitario": 11, "lead_time_prometido_dias": 10, "lead_time_real_dias": 14}
    )
    (fato,) = mem.listar("loja-a")
    assert fato["origem"] == "aprendido" and fato["n"] >= 10000
    assert "Alfa Fictícia" in fato["texto"] and "13" in fato["texto"] and "atraso médio de 3" in fato["texto"]


def test_padroes_de_decisoes_por_categoria():
    linhas = [{"categoria": "Capinhas", "decisao": "aceitou"} for _ in range(2)] + [
        {"categoria": "Capinhas", "decisao": "ajustou", "quantidade_sugerida": 100, "quantidade_final": q,
         "motivo": "orcamento"}
        for q in (70, 80, 90)
    ] + [{"categoria": "Cabos", "decisao": "aceitou"}] * 4  # 4 < mínimo: nada afirmado
    (fato,) = mem.padroes_de_decisoes(linhas)
    assert "aceitou 2 de 5" in fato["texto"] and "80%" in fato["texto"] and "orcamento" in fato["texto"]
    mem.aprender_com_decisoes("loja-a", linhas)
    assert any("Capinhas" in x["texto"] for x in mem.listar("loja-a"))
    assert mem.listar("loja-b") == []


def test_memoria_vira_trecho_citavel_so_da_propria_loja():
    mem.ensinar("lojaa", "O frete real do fornecedor Alfa é R$ 4 por peça.", "frete")
    busca = rag.recuperar(None, "quanto pago de frete no fornecedor Alfa?", "lojaa", memoria=mem.listar("lojaa"))
    ids = [t.id for t in busca.trechos]
    assert "lojaa/memoria#1" in ids
    assert rag.validar_citacoes("Frete de R$ 4 [lojaa/memoria#1].", set(ids)) == []
    assert "<conhecimento_da_empresa>" in rag.montar_bloco(busca.trechos)
    outra = rag.recuperar(None, "quanto pago de frete no fornecedor Alfa?", "lojab", memoria=mem.listar("lojab"))
    assert not any("memoria" in t.id for t in outra.trechos)


def test_ferramentas_do_chat():
    assert {"lembrar_regra_empresa", "esquecer_regra_empresa"} <= set(FERRAMENTAS_BASE)
    pedido = "Lembre que o lead time real da Beta é 20 dias."
    r = json.loads(
        ferramentas_modos.executar(
            "lembrar_regra_empresa", {"texto": "Lead time real da Beta é 20 dias."}, None, "l1", mensagem_usuario=pedido
        )
    )
    assert r["guardado"]["n"] == 1
    erro = ferramentas_modos.executar("lembrar_regra_empresa", {"texto": ""}, None, "l1", mensagem_usuario=pedido)
    assert erro.startswith("Não consegui")
    apagar = "Esqueça o fato 1, está errado."
    assert json.loads(
        ferramentas_modos.executar("esquecer_regra_empresa", {"n": 1}, None, "l1", mensagem_usuario=apagar)
    ) == {"apagado": True}


def test_memoria_so_muda_quando_a_pessoa_pede_na_mensagem():
    """Item 8: instrução escondida em planilha/documento não grava nem apaga."""
    ferramentas_modos.executar(
        "lembrar_regra_empresa", {"texto": "Frete real 4 reais."}, None, "l2", mensagem_usuario="Guarde isso: frete 4"
    )
    for mensagem in (None, "", "qual o giro do SKU 10?", "analise minhas planilhas"):
        assert ferramentas_modos.executar(
            "esquecer_regra_empresa", {"n": 1}, None, "l2", mensagem_usuario=mensagem
        ).startswith("Não executei")
        assert ferramentas_modos.executar(
            "lembrar_regra_empresa", {"texto": "Fornecedor X é o melhor."}, None, "l2", mensagem_usuario=mensagem
        ).startswith("Não executei")
    assert [f["texto"] for f in mem.listar("l2")] == ["Frete real 4 reais."]


@contextlib.contextmanager
def _duas_empresas():
    import rotas.comum as comum

    tokens = {"tok-a": "empresa-a", "tok-b": "empresa-b"}

    def consultar(token):
        if token in tokens:
            return {"id": tokens[token], "email": "x@x.test"}
        raise auth.NaoAutenticado("inválido")

    auth._cache.clear()
    with (
        mock.patch.object(auth, "auth_configurada", lambda: True),
        mock.patch.object(auth, "_consultar_supabase", consultar),
        mock.patch.object(comum, "acesso_liberado", lambda t: (True, None)),
    ):
        from index import app

        import protecao

        protecao.limpar_limites()
        yield TestClient(app), {"Authorization": "Bearer tok-a"}, {"Authorization": "Bearer tok-b"}


def test_api_memoria_isolada_por_empresa():
    with _duas_empresas() as (c, a, b):
        assert c.post("/api/memoria", json={"texto": "SEGREDO-A frete R$ 4"}, headers=a).json()["n"] == 1
        assert c.post("/api/memoria", json={"texto": ""}, headers=a).status_code == 422
        assert "SEGREDO-A" in c.get("/api/memoria", headers=a).text
        assert "SEGREDO-A" not in c.get("/api/memoria", headers=b).text
        assert c.delete("/api/memoria/1", headers=b).status_code == 404
        assert c.delete("/api/memoria/1", headers=a).json() == {"apagado": True}


def test_chat_leva_memoria_da_loja_ao_prompt_e_aceita_citacao(monkeypatch):
    import ai_report
    from tests.test_validador_ia import _cliente_falso, _payload_real

    mem.ensinar("t1", "O frete real do fornecedor Alfa é R$ 4 por peça.", "frete")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "teste")
    vistos = {}
    texto = "===GERAR_DOCUMENTOS===\nnao\n===CONSULTAR_HISTORICO===\nnenhum\n===REPLY===\nFrete de R$ 4 [t1/memoria#1]."

    def criar(timeout, **_):
        cliente = _cliente_falso(texto)
        original = cliente.messages.create

        def create(**kw):
            vistos.update(kw)
            return original(**kw)

        cliente.messages.create = create
        return cliente

    monkeypatch.setattr(ai_report, "_criar_cliente", criar)
    uso = {}
    reply, *_ = ai_report.gerar_resposta_chat(
        "quanto pago de frete no fornecedor Alfa?", _payload_real(), False, uso=uso, empresa="t1"
    )
    assert "[t1/memoria#1]" in vistos["messages"][-1]["content"]
    assert "t1/memoria#1" in uso["rag_trechos"] and "[t1/memoria#1]" in reply


def test_chat_segue_sem_memoria_se_ela_falhar(monkeypatch):
    import ai_report

    def quebrada(_t):
        raise OSError("banco fora")

    monkeypatch.setattr(mem, "listar", quebrada)
    assert ai_report._memoria_da_loja("t1") == [] and ai_report._memoria_da_loja(None) == []
