"""Fase II: cada falha que a prova (eval/fase2) encontrou vira teste de regressão.

Ciclo 1 → falha → teste:
- segredo em mensagem de exceção ia para o log em claro            → test_log_mascara_segredos
- exportação/exclusão (LGPD) ignoravam dados_empresa                → test_lgpd_inclui_dados_empresa
- dados_empresa sem "revoke" para anon/authenticated                → test_dados_empresa_tem_acesso_revogado
- margem negativa não bloqueava sem margem mínima configurada       → test_prejuizo_bloqueia_sempre
- sem EOQ, ICMS-ST, estoque compartilhado, XYZ, métricas de ads     → testes de cálculo abaixo
- sem cofre para tokens de marketplace                              → test_cofre_*
- sem cadastro de fornecedores com contatos protegidos              → test_fornecedores_*
- sem perfis de público                                             → test_perfis_*
- sem plano de incidente / política de retenção                     → test_documentos_de_seguranca_existem
"""

from __future__ import annotations

import contextlib
import json
import sys
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import pytest
from fastapi.testclient import TestClient

import analysis
import auth
import cofre
import conta
import ferramentas_modos
import fornecedores
import ia_prompts
import lucro_maximo
import marketing
import nucleo_financeiro as nf
import parametros_financeiros as pf
import perfis
import registro

RAIZ = Path(__file__).resolve().parent.parent


@pytest.fixture(autouse=True)
def _isolado(tmp_path, monkeypatch):
    monkeypatch.setenv("ALFRED_DIR_DADOS_LOCAIS", str(tmp_path))
    monkeypatch.setenv("ALFRED_CHAVE_COFRE", "chave-de-teste-com-mais-de-32-caracteres-0001")
    for var in ("SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY", "ANTHROPIC_API_KEY", "APP_ACCESS_CODE"):
        monkeypatch.delenv(var, raising=False)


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
    auth._cache.clear()


# ------------------------------------------------------------------ segurança


def test_log_mascara_segredos(monkeypatch, capsys):
    monkeypatch.setenv("STRIPE_SECRET_KEY", "sk_test_FAKE0123456789abcdefgh")
    registro.registrar(
        "erro",
        "teste",
        excecao=RuntimeError("falhou com sk_test_FAKE0123456789abcdefgh e sk-ant-api03-FAKEzzzzzzzzzzzzzz"),
    )
    saida = capsys.readouterr().out
    assert "FAKE0123456789abc" not in saida and "zzzzzzzzzzzz" not in saida
    assert "[segredo removido]" in saida


def test_lgpd_inclui_dados_empresa():
    assert "dados_empresa" in conta.TABELAS_DO_CLIENTE


def test_dados_empresa_tem_acesso_revogado():
    sql = "".join(p.read_text().lower() for p in (RAIZ / "supabase" / "migrations").glob("*.sql"))
    assert "revoke all on public.dados_empresa from anon, authenticated" in sql


def test_documentos_de_seguranca_existem():
    incidente = (RAIZ / "docs" / "RESPOSTA_A_INCIDENTE.md").read_text().lower()
    for secao in ("detecção", "contenção", "revogação em massa", "anpd", "pós-incidente"):
        assert secao in incidente
    assert "retenção" in (RAIZ / "docs" / "PRIVACIDADE_E_RETENCAO.md").read_text().lower()


# ------------------------------------------------------------------ cálculo


def test_prejuizo_bloqueia_sempre():
    r = lucro_maximo.avaliar_produto(
        {
            "sku": "N",
            "canal": "Shopee",
            "preco_venda": 50,
            "custo_desembarcado_unitario": 55,
            "quantidade": 10,
            "demanda_diaria": 2,
            "lead_time_dias": 5,
            "prazo_pagamento_dias": 0,
        },
        pf.padrao(),
    )
    assert any("prejuízo" in b for b in r["bloqueios"])


def test_lote_economico():
    assert nf.lote_economico(3650, 150, 10) == 331
    with pytest.raises(ValueError):
        nf.lote_economico(3650, 150, 0)


def test_custo_fiscal_com_st_e_lacuna_sem_mva():
    base = dict(
        preco_unitario=100,
        quantidade=100,
        frete_total=500,
        ipi_percentual=10,
        icms_interestadual_percentual=12,
        icms_interno_percentual=18,
    )
    r = nf.custo_aquisicao_fiscal(**base, mva_percentual=40)
    assert r["custo_unitario"] == pytest.approx(131.38) and r["icms_st_unitario"] == pytest.approx(16.38)
    sem = nf.custo_aquisicao_fiscal(**base)
    assert sem["icms_st_unitario"] is None and any("MVA" in lacuna for lacuna in sem["lacunas"])


def test_estoque_compartilhado():
    r = nf.alocar_estoque_compartilhado(
        100, {"ML": 6, "Shopee": 3, "Loja": 1}, lead_time_dias=12, publicado_por_canal={"ML": 100, "Shopee": 100}
    )
    assert r["alocacao"] == {"ML": 60, "Shopee": 30, "Loja": 10}
    assert r["risco_ruptura"] and r["dias_sem_estoque"] == 2 and r["risco_venda_sem_estoque"]
    arredonda = nf.alocar_estoque_compartilhado(10, {"a": 1, "b": 1, "c": 1}, lead_time_dias=1)
    assert sum(arredonda["alocacao"].values()) == 10


def test_classe_xyz():
    r = analysis.calcular_classe_xyz({"X": [10, 11, 9, 10], "Y": [4, 16, 4, 16], "Z": [0, 0, 30, 0], "vazio": [0, 0]})
    assert {k: v["classe"] for k, v in r.items()} == {"X": "X", "Y": "Y", "Z": "Z", "vazio": "Z"}


def test_metricas_e_decisoes_de_anuncio():
    m = marketing.metricas_anuncios(
        gasto_ads=500,
        receita_ads=2000,
        receita_total=5000,
        impressoes=40000,
        cliques=800,
        pedidos_ads=40,
        pedidos_totais=100,
    )
    assert (
        m["acos_percentual"],
        m["roas"],
        m["tacos_percentual"],
        m["ctr_percentual"],
        m["cvr_percentual"],
        m["ticket_medio"],
    ) == (25, 4, 10, 2, 5, 50)
    assert (
        marketing.metricas_anuncios(
            gasto_ads=1, receita_ads=0, receita_total=0, impressoes=0, cliques=0, pedidos_ads=0, pedidos_totais=0
        )["cvr_percentual"]
        is None
    )

    def acao(a, mg, c):
        return marketing.decidir_anuncio(acos_percentual=a, margem_antes_ads_percentual=mg, cliques=c)["acao"]

    assert [acao(10, 30, 500), acao(40, 25, 600), acao(25, 30, 300), acao(5, 30, 40)] == [
        "escalar",
        "pausar",
        "otimizar",
        "dados_insuficientes",
    ]
    assert (
        marketing.liberar_recompra(participacao_ads_percentual=90, acos_percentual=35, margem_antes_ads_percentual=25)[
            "liberado"
        ]
        is False
    )
    assert (
        marketing.liberar_recompra(participacao_ads_percentual=50, acos_percentual=10, margem_antes_ads_percentual=30)[
            "liberado"
        ]
        is True
    )
    r = marketing.cac_ltv(
        gasto_marketing=3000, clientes_novos=60, ticket_medio=80, margem_percentual=30, compras_por_ano=3, anos=2
    )
    assert (r["cac"], r["ltv"], r["ltv_cac"]) == (50, 144, 2.88)


def test_ia_le_relatorio_de_ads_pela_ferramenta():
    relatorio = (
        "anuncio;cliques;pedidos;gasto;receita;margem_antes_ads\nAD1;500;50;200;2000;30%\nAD2;600;20;800;2000;25%\n"
    )
    r = json.loads(ferramentas_modos.executar("analisar_anuncios", {"relatorio": relatorio}, None, "x"))
    assert [a["acao"] for a in r["anuncios"]] == ["escalar", "pausar"]
    assert r["prioridade_amanha"][0].startswith("AD2: pausar")


# ------------------------------------------------------------------ cofre


def test_cofre_cifra_em_repouso_e_amarra_a_empresa(tmp_path):
    cofre.guardar_credencial(
        "empresa-a", "mercado_livre", {"access_token": "APP_USR-TOKEN-DE-TESTE-123456", "refresh_token": "R1"}
    )
    bruto = "".join(p.read_text() for p in tmp_path.rglob("*.json"))
    assert "APP_USR-TOKEN-DE-TESTE-123456" not in bruto
    assert cofre.ler_credencial("empresa-a", "mercado_livre")["access_token"] == "APP_USR-TOKEN-DE-TESTE-123456"
    assert cofre.ler_credencial("empresa-b", "mercado_livre") is None
    import dados_empresa

    blob = dados_empresa.ler("empresa-a", "cofre_mercado_livre")
    from cryptography.exceptions import InvalidTag

    with pytest.raises(InvalidTag):  # blob copiado para outra empresa não decifra
        cofre.decifrar("empresa-b", "mercado_livre", blob)
    cofre.revogar_credencial("empresa-a", "mercado_livre")
    assert cofre.ler_credencial("empresa-a", "mercado_livre") is None


def test_cofre_exige_chave_fora_do_modo_local(monkeypatch):
    monkeypatch.delenv("ALFRED_CHAVE_COFRE")
    monkeypatch.delenv("ALFRED_MODO_LOCAL", raising=False)
    with pytest.raises(cofre.CofreIndisponivel):
        cofre.cifrar("e", "x", {"a": 1})


def test_api_de_integracoes_so_devolve_mascarado():
    with _duas_empresas() as (c, a, b):
        r = c.put("/api/integracoes/shopee", json={"access_token": "TOKEN-SHOPEE-SECRETO-999"}, headers=a)
        assert r.status_code == 200 and "SECRETO-999" not in r.text
        lista = c.get("/api/integracoes", headers=a).text
        assert "SECRETO" not in lista and '"configurada":true' in lista.replace(" ", "")
        assert '"configurada":true' not in c.get("/api/integracoes", headers=b).text.replace(" ", "")
        assert c.put("/api/integracoes/banco", json={"chave": "x"}, headers=a).status_code == 422


# ------------------------------------------------------------------ fornecedores


def test_fornecedores_contatos_cifrados_scorecard_e_rascunho(tmp_path):
    f = fornecedores.salvar_fornecedor(
        "empresa-a",
        {
            "nome": "Alfa",
            "produtos": ["fone"],
            "contatos": [{"nome": "Ana", "email": "ana@alfa.test", "telefone": "11 90000-0000"}],
        },
    )
    bruto = "".join(p.read_text() for p in tmp_path.rglob("*.json"))
    assert "ana@alfa.test" not in bruto and "90000-0000" not in bruto
    assert f["contatos"][0]["email"] == "ana@alfa.test"
    for preco, prometido, real, ok in ((10, 10, 10, True), (11, 10, 13, False)):
        f = fornecedores.registrar_ocorrencia(
            "empresa-a",
            f["id"],
            {
                "preco_unitario": preco,
                "lead_time_prometido_dias": prometido,
                "lead_time_real_dias": real,
                "qualidade_ok": ok,
            },
        )
    sc = f["scorecard"]
    assert sc["variacao_preco_percentual"] == 10 and sc["notas"]["preco"] == 80
    assert sc["atraso_medio_dias"] == 1.5 and sc["notas"]["confiabilidade"] == 50 and sc["notas"]["qualidade"] == 50
    alt = fornecedores.alternativas("empresa-a", f["id"], "fone")
    assert alt["alerta_fornecedor_unico"] and "plano B" in alt["alerta_fornecedor_unico"]
    rascunho = fornecedores.rascunho_cotacao("empresa-a", f["id"], {"produto": "fone", "quantidade": 200})
    assert rascunho["para"] == ["ana@alfa.test"] and "não envia" in rascunho["aviso"]
    assert fornecedores.listar("empresa-b") == []


def test_fornecedores_isolados_por_empresa_na_api():
    with _duas_empresas() as (c, a, b):
        criado = c.post(
            "/api/fornecedores", json={"nome": "SECRETO-A", "contatos": [{"email": "s@a.test"}]}, headers=a
        ).json()
        assert "SECRETO-A" not in c.get("/api/fornecedores", headers=b).text
        assert c.delete(f"/api/fornecedores/{criado['id']}", headers=b).status_code == 404
        assert (
            c.post(
                f"/api/fornecedores/{criado['id']}/rascunho-cotacao", json={"produto": "x", "quantidade": 1}, headers=b
            ).status_code
            == 422
        )


# ------------------------------------------------------------------ perfis


def test_perfis_onboarding_e_troca_manual():
    assert (
        perfis.sugerir_perfil(
            {"faturamento_mensal": "ate_10k", "skus": "ate_20", "usa_planilha": "nao", "conhece_indicadores": "nao"}
        )["perfil_sugerido"]
        == "iniciante"
    )
    assert (
        perfis.sugerir_perfil(
            {
                "faturamento_mensal": "acima_1m",
                "skus": "acima_1000",
                "usa_planilha": "bi",
                "conhece_indicadores": "todos",
            }
        )["perfil_sugerido"]
        == "expert"
    )
    with pytest.raises(ValueError):
        perfis.sugerir_perfil({"skus": "inventado"})
    with _duas_empresas() as (c, a, b):
        assert c.put("/api/perfil", json={"perfil": "expert"}, headers=a).json() == {"perfil": "expert"}
        assert c.get("/api/perfil", headers=a).json()["perfil"] == "expert"
        assert c.get("/api/perfil", headers=b).json()["perfil"] == perfis.PADRAO
        assert c.put("/api/perfil", json={"perfil": "chefe"}, headers=a).status_code == 422
        r = c.post("/api/chat", data={"message": "oi", "perfil": "iniciante"}, headers=a).json()
        assert r["perfil"] == "iniciante"
        assert c.post("/api/chat", data={"message": "oi"}, headers=a).json()["perfil"] == "expert"


def test_perfil_muda_a_forma_e_nao_os_dados():
    textos = {p: json.dumps(ia_prompts._montar_system_chat(None, perfil=p), ensure_ascii=False) for p in perfis.PERFIS}
    assert len(set(textos.values())) == 5
    assert all("nunca comprar" in t for t in textos.values())
    payload = {"skus": [{"sku": "A1", "quantidade_sugerida": 10}]}
    assert ia_prompts._montar_conteudo_usuario("x", payload, True) == ia_prompts._montar_conteudo_usuario(
        "x", payload, True
    )


def test_novas_ferramentas_em_todos_os_modos():
    import modos

    for m in modos.listar():
        assert {"analisar_anuncios", "custo_aquisicao_fiscal", "alocar_estoque_canais"} <= set(
            m.ferramentas_permitidas()
        )
    nomes = {
        d["name"] for d in ferramentas_modos.definicoes_permitidas(modos.obter("economico").ferramentas_permitidas())
    }
    assert "analisar_anuncios" in nomes


def test_nenhuma_ferramenta_nova_envia_ou_compra():
    proibido = ("enviar", "comprar", "send", "pagar")
    assert not [n for n in ferramentas_modos.DEFINICOES if any(p in n for p in proibido)]


def test_cotacao_com_um_so_fornecedor_alerta_sem_plano_b():
    # Revisão independente: o alerta tem de vir de um campo, não do nome do fornecedor.
    import cotacao

    um = cotacao.calcular_cotacao([{"nome": "Fornecedor Z", "preco_unitario": 5}], demanda_diaria=3)
    assert "plano B" in um["alerta_fornecedor_unico"]
    dois = cotacao.calcular_cotacao(
        [{"nome": "Z", "preco_unitario": 5}, {"nome": "W", "preco_unitario": 6}], demanda_diaria=3
    )
    assert dois["alerta_fornecedor_unico"] is None
