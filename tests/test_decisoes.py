"""Registro de decisões do comprador (src/decisoes.py): montagem/validação,
privacidade, e gravação tolerante a falha (banco indisponível)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import decisoes  # noqa: E402
from decisoes import (  # noqa: E402
    DecisaoInvalida,
    montar_registros,
    pseudonimizar_usuario,
    registrar,
    remover_dados_pessoais,
    validar_registros_pendentes,
)


def _payload():
    return {
        "analise_id": "abc123",
        "data_referencia": "2026-10-01",
        "versao_metodo_previsao": "previsao-v1",
        "skus": [
            {"sku": "A", "produto": "Fone", "categoria": "Eletrônicos", "quantidade_sugerida": 100,
             "fornecedor_recomendado": "Forn A", "urgencia": "Crítico", "estoque_atual": 3,
             "previsao_periodo": 120.5, "confianca_previsao": "alta", "nome_cliente": "Maria da Silva"},
            {"sku": "B", "produto": "Cabo", "categoria": "Eletrônicos", "quantidade_sugerida": 40,
             "fornecedor_recomendado": "Forn B", "urgencia": "Atenção"},
            {"sku": "C", "produto": "Capa", "categoria": "Acessórios", "quantidade_sugerida": 0,
             "fornecedor_recomendado": "Forn C", "urgencia": "OK"},
        ],
    }


class _ClienteFalso:
    def __init__(self, falhar: Exception | None = None):
        self.falhar = falhar
        self.upserts = []

    def table(self, nome):
        self.tabela = nome
        return self

    def upsert(self, registros, on_conflict=None):
        self.upserts.append((self.tabela, registros, on_conflict))
        return self

    def execute(self):
        if self.falhar:
            raise self.falhar
        return self


# ---------------------------------------------------------------------------
# Montagem e validação
# ---------------------------------------------------------------------------


def test_aceitar_tudo_em_um_clique_so_pega_skus_com_compra_sugerida():
    registros = montar_registros(_payload(), [{"sku": "*", "decisao": "aceitou"}], usuario="nav-1")
    assert [r["sku"] for r in registros] == ["A", "B"]
    a = registros[0]
    assert a["decisao"] == "aceitou" and a["quantidade_final"] == 100 and a["fornecedor_final"] == "Forn A"
    assert a["analise_id"] == "abc123" and a["versao_metodo_previsao"] == "previsao-v1"
    assert a["tenant_id"] == "padrao"
    assert a["versao_alfred"]


def test_aceitar_tudo_com_ajuste_por_excecao():
    itens = [
        {"sku": "*", "decisao": "aceitou"},
        {"sku": "B", "decisao": "ajustou", "quantidade_final": 25, "motivos": ["orçamento"]},
    ]
    registros = {r["sku"]: r for r in montar_registros(_payload(), itens)}
    assert registros["A"]["decisao"] == "aceitou"
    assert registros["B"]["decisao"] == "ajustou"
    assert registros["B"]["quantidade_final"] == 25
    assert registros["B"]["fornecedor_final"] == "Forn B"
    assert registros["B"]["motivos"] == ["orcamento"]


def test_ajuste_de_fornecedor():
    r = montar_registros(_payload(), [{"sku": "A", "decisao": "ajustou", "fornecedor_final": "Forn X",
                                       "motivos": ["prazo"]}])[0]
    assert r["quantidade_final"] == 100 and r["fornecedor_final"] == "Forn X"


@pytest.mark.parametrize("decisao", ["recusou", "adiou"])
def test_recusar_e_adiar_zeram_a_compra(decisao):
    r = montar_registros(_payload(), [{"sku": "A", "decisao": decisao, "motivos": ["preco"]}])[0]
    assert r["quantidade_final"] == 0 and r["fornecedor_final"] is None


def test_adiar_nao_exige_motivo_mas_recusar_e_ajustar_sim():
    assert montar_registros(_payload(), [{"sku": "A", "decisao": "adiou"}])[0]["motivos"] == []
    with pytest.raises(DecisaoInvalida, match="motivo"):
        montar_registros(_payload(), [{"sku": "A", "decisao": "recusou"}])
    with pytest.raises(DecisaoInvalida, match="motivo"):
        montar_registros(_payload(), [{"sku": "A", "decisao": "ajustou", "quantidade_final": 10}])


@pytest.mark.parametrize(
    "item, trecho",
    [
        ({"sku": "Z", "decisao": "aceitou"}, "não está nesta análise"),
        ({"sku": "A", "decisao": "talvez"}, "inválida"),
        ({"sku": "A", "decisao": "aceitou", "quantidade_final": 50}, "use 'ajustou'"),
        ({"sku": "A", "decisao": "ajustou", "quantidade_final": 100, "motivos": ["preco"]}, "use 'aceitou'"),
        ({"sku": "A", "decisao": "ajustou", "quantidade_final": -1, "motivos": ["preco"]}, "negativa"),
        ({"sku": "A", "decisao": "ajustou", "quantidade_final": "muito", "motivos": ["preco"]}, "inválida"),
        ({"sku": "A", "decisao": "recusou", "motivos": ["humor"]}, "motivo desconhecido"),
    ],
)
def test_itens_invalidos_explicam_o_motivo(item, trecho):
    with pytest.raises(DecisaoInvalida, match=trecho):
        montar_registros(_payload(), [item])


def test_sku_duplicado_e_invalido():
    with pytest.raises(DecisaoInvalida, match="mais de uma decisão"):
        montar_registros(_payload(), [{"sku": "A", "decisao": "aceitou"}, {"sku": "A", "decisao": "adiou"}])


def test_analise_sem_id_e_invalida():
    payload = _payload()
    del payload["analise_id"]
    with pytest.raises(DecisaoInvalida, match="analise_id"):
        montar_registros(payload, [{"sku": "A", "decisao": "aceitou"}])


def test_motivo_aceita_variacoes_de_escrita():
    r = montar_registros(_payload(), [{"sku": "A", "decisao": "recusou",
                                       "motivos": ["Demanda diferente", "Promoção planejada", "PREÇO"]}])[0]
    assert r["motivos"] == ["demanda_diferente_da_prevista", "promocao_planejada", "preco"]


# ---------------------------------------------------------------------------
# Privacidade e tenant
# ---------------------------------------------------------------------------


def test_snapshot_so_leva_campos_da_lista_branca():
    r = montar_registros(_payload(), [{"sku": "A", "decisao": "aceitou"}])[0]
    assert "nome_cliente" not in r["contexto"]
    assert r["contexto"]["previsao_periodo"] == 120.5
    assert r["contexto"]["estoque_atual"] == 3


def test_comentario_sem_dados_pessoais():
    texto = ("Cliente João CPF 123.456.789-09, email joao@exemplo.com, tel (11) 98765-4321, "
             "CEP 01310-100, CNPJ 12.345.678/0001-90 pediu atacado")
    limpo = remover_dados_pessoais(texto)
    for dado in ("123.456.789-09", "joao@exemplo.com", "98765-4321", "01310-100", "12.345.678/0001-90"):
        assert dado not in limpo
    assert "pediu atacado" in limpo
    assert len(remover_dados_pessoais("x" * 2000)) == 500
    assert remover_dados_pessoais("   ") is None


def test_usuario_pseudonimizado_e_estavel():
    a1 = pseudonimizar_usuario("navegador-123", "loja1")
    assert a1 == pseudonimizar_usuario("navegador-123", "loja1")
    assert a1 != pseudonimizar_usuario("navegador-123", "loja2")
    assert "navegador" not in a1 and a1.startswith("u_")
    assert pseudonimizar_usuario("", "loja1") == "anonimo"


def test_tenant_vem_do_ambiente(monkeypatch):
    monkeypatch.setenv("ALFRED_TENANT_ID", "cliente-xyz")
    r = montar_registros(_payload(), [{"sku": "A", "decisao": "aceitou"}])[0]
    assert r["tenant_id"] == "cliente-xyz"


def test_registros_pendentes_sao_revalidados_e_ganham_o_tenant_do_servidor(monkeypatch):
    registros = montar_registros(_payload(), [{"sku": "A", "decisao": "aceitou"}])
    adulterado = [{**registros[0], "tenant_id": "outro-cliente", "campo_estranho": 1,
                   "comentario": "ligar 11 98765-4321",
                   "contexto": {**registros[0]["contexto"], "cpf_cliente": "123.456.789-09"}}]
    monkeypatch.setenv("ALFRED_TENANT_ID", "meu-cliente")
    validos = validar_registros_pendentes(adulterado)
    assert validos[0]["tenant_id"] == "meu-cliente"
    assert "campo_estranho" not in validos[0]
    assert "cpf_cliente" not in validos[0]["contexto"]
    assert "98765" not in validos[0]["comentario"]
    with pytest.raises(DecisaoInvalida):
        validar_registros_pendentes([{**registros[0], "decisao": "hackeou"}])


# ---------------------------------------------------------------------------
# Gravação tolerante a falha
# ---------------------------------------------------------------------------


def test_grava_com_upsert_idempotente():
    cliente = _ClienteFalso()
    registros = montar_registros(_payload(), [{"sku": "*", "decisao": "aceitou"}])
    resultado = registrar(registros, client=cliente)
    assert resultado.registrados == 2 and resultado.pendentes == [] and resultado.aviso is None
    tabela, enviados, conflito = cliente.upserts[0]
    assert tabela == "decisoes_compra" and conflito == "tenant_id,analise_id,sku" and enviados == registros


def test_banco_nao_configurado_devolve_pendentes_com_aviso(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)
    registros = montar_registros(_payload(), [{"sku": "*", "decisao": "aceitou"}])
    resultado = registrar(registros)
    assert resultado.registrados == 0
    assert resultado.pendentes == registros
    assert "Nada foi perdido" in resultado.aviso


def test_banco_pausado_ou_fora_do_ar_nao_levanta_excecao():
    registros = montar_registros(_payload(), [{"sku": "*", "decisao": "aceitou"}])
    resultado = registrar(registros, client=_ClienteFalso(falhar=TimeoutError("timed out")))
    assert resultado.registrados == 0
    assert resultado.pendentes == registros
    assert "TimeoutError" in resultado.aviso and "pausado" in resultado.aviso


def test_falha_ao_criar_o_cliente_vira_pendencia(monkeypatch):
    def quebra():
        raise ConnectionError("dns")

    monkeypatch.setattr(decisoes, "_obter_client", quebra)
    resultado = registrar(montar_registros(_payload(), [{"sku": "A", "decisao": "adiou"}]))
    assert resultado.registrados == 0 and len(resultado.pendentes) == 1
    assert "ConnectionError" in resultado.aviso


def test_lista_vazia():
    assert registrar([]).registrados == 0
