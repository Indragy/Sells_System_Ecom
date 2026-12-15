"""
Testes para src/decisoes.py: registro de decisões do comprador (Parte 3 da
Fase 2). Mesmo princípio de test_chat_logs.py — sem SUPABASE_URL/
SUPABASE_SERVICE_ROLE_KEY, toda função de persistência levanta
HistoricoIndisponivel; a agregação/conta em si é testada com um cliente
Supabase falso (sem precisar de rede) ou, quando é pura (sem I/O), direto.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import decisoes  # noqa: E402
from decisoes import (  # noqa: E402
    DecisaoInvalida,
    calcular_resultados_decisoes,
    exportar_decisoes_csv,
    exportar_decisoes_jsonl,
    fechar_resultado_decisoes,
    obter_painel_aprendizado,
    registrar_decisoes,
)
from historico import HistoricoIndisponivel  # noqa: E402


# ---------------------------------------------------------------------------
# Cliente Supabase falso (genérico o bastante para insert/select/update com
# os filtros que decisoes.py usa) — mesmo espírito de test_chat_logs.py.
# ---------------------------------------------------------------------------
class _Resposta:
    def __init__(self, data):
        self.data = data


class _TabelaFalsa:
    def __init__(self, armazenamento: dict, nome: str):
        self._armazenamento = armazenamento
        self._nome = nome
        self._filtros: list[tuple] = []
        self._modo: str | None = None
        self._payload = None

    def insert(self, registros):
        self._modo = "insert"
        self._payload = registros
        return self

    def select(self, *_args, **_kwargs):
        self._modo = "select"
        return self

    def update(self, valores):
        self._modo = "update"
        self._payload = valores
        return self

    def is_(self, campo, valor):
        self._filtros.append(("is", campo, valor))
        return self

    def lte(self, campo, valor):
        self._filtros.append(("lte", campo, valor))
        return self

    def eq(self, campo, valor):
        self._filtros.append(("eq", campo, valor))
        return self

    def range(self, inicio, fim):
        self._filtros.append(("range", inicio, fim))
        return self

    def execute(self):
        linhas = self._armazenamento.setdefault(self._nome, [])
        if self._modo == "insert":
            for registro in self._payload:
                registro_com_id = dict(registro)
                registro_com_id.setdefault("id", len(linhas) + 1)
                linhas.append(registro_com_id)
            return _Resposta(self._payload)
        if self._modo == "update":
            # Todas as condições .eq() precisam valer (AND), como no Postgres.
            condicoes = [(f[1], f[2]) for f in self._filtros if f[0] == "eq"]
            for linha in linhas:
                if all(linha.get(campo) == valor for campo, valor in condicoes):
                    linha.update(self._payload)
            return _Resposta([])

        resultado = list(linhas)
        for filtro in self._filtros:
            if filtro[0] == "eq":
                campo, valor = filtro[1], filtro[2]
                resultado = [l for l in resultado if l.get(campo) == valor]
            elif filtro[0] == "is" and filtro[2] == "null":
                campo = filtro[1]
                resultado = [l for l in resultado if l.get(campo) is None]
            elif filtro[0] == "lte":
                campo, valor = filtro[1], filtro[2]
                resultado = [l for l in resultado if (l.get(campo) or "") <= valor]
            elif filtro[0] == "range":
                inicio, fim = filtro[1], filtro[2]
                resultado = resultado[inicio : fim + 1]
        return _Resposta(resultado)


class _ClientFalso:
    def __init__(self, armazenamento: dict | None = None):
        self._armazenamento = armazenamento if armazenamento is not None else {}
        # Linhas de fixture sem tenant explícito pertencem à empresa dos testes.
        for linhas in self._armazenamento.values():
            for linha in linhas:
                linha.setdefault("tenant_id", "empresa-a")

    def table(self, nome):
        return _TabelaFalsa(self._armazenamento, nome)

    def rpc(self, nome, params):
        # Espelha fechar_decisoes_em_lote (migração 20261214170000): atualiza
        # só as linhas do tenant informado, uma por id.
        assert nome == "fechar_decisoes_em_lote", nome
        linhas = self._armazenamento.setdefault("decisoes_compra", [])
        alteradas = 0
        for r in params["p_resultados"]:
            for linha in linhas:
                if linha.get("id") == r["id"] and linha.get("tenant_id") == params["p_tenant"]:
                    linha.update({k: v for k, v in r.items() if k != "id"})
                    alteradas += 1

        class _R:
            def execute(self_inner):
                return type("Resp", (), {"data": alteradas})()

        return _R()


def _decisao_valida(**overrides) -> dict:
    base = {
        "analise_id": "analise-1",
        "sku": "SKU_X",
        "categoria": "Eletrônicos",
        "decisao": "aceitou",
        "quantidade_sugerida": 50,
        "previsao_demanda_diaria": 10.0,
    }
    base.update(overrides)
    return base


# ---------------------------------------------------------------------------
# registrar_decisoes
# ---------------------------------------------------------------------------
def test_registrar_decisoes_sem_supabase_configurado_levanta_erro_especifico(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)

    with pytest.raises(HistoricoIndisponivel):
        registrar_decisoes([_decisao_valida()], tenant_id="empresa-a")


def test_registrar_decisoes_falta_campo_obrigatorio_levanta_decisao_invalida(monkeypatch):
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso())

    with pytest.raises(DecisaoInvalida):
        registrar_decisoes([{"sku": "SKU_X", "decisao": "aceitou"}], tenant_id="empresa-a")  # falta analise_id


def test_registrar_decisoes_valor_invalido_em_decisao_levanta_erro(monkeypatch):
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso())

    with pytest.raises(DecisaoInvalida):
        registrar_decisoes([_decisao_valida(decisao="comprou_tudo")], tenant_id="empresa-a")


def test_registrar_decisoes_motivo_fora_da_lista_levanta_erro(monkeypatch):
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso())

    with pytest.raises(DecisaoInvalida):
        registrar_decisoes([_decisao_valida(decisao="recusou", motivo="porque_sim")], tenant_id="empresa-a")


def test_registrar_decisoes_lote_invalido_nao_grava_nada(monkeypatch):
    armazenamento: dict = {}
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso(armazenamento))

    with pytest.raises(DecisaoInvalida):
        registrar_decisoes([_decisao_valida(sku="SKU_OK"), {"sku": "SKU_RUIM", "decisao": "aceitou"}], tenant_id="empresa-a")

    assert armazenamento.get("decisoes_compra", []) == []  # tudo ou nada


def test_registrar_decisoes_grava_sempre_o_tenant_do_usuario(monkeypatch):
    armazenamento: dict = {}
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso(armazenamento))

    resultado = registrar_decisoes([_decisao_valida(), _decisao_valida(sku="SKU_Y", decisao="recusou", motivo="preco")], tenant_id="empresa-a")

    assert resultado.linhas_recebidas == 2
    assert resultado.linhas_gravadas == 2
    gravados = armazenamento["decisoes_compra"]
    assert len(gravados) == 2
    assert all(g["tenant_id"] == "empresa-a" for g in gravados)
    assert gravados[1]["motivo"] == "preco"


def test_registrar_decisoes_lista_vazia_devolve_zero(monkeypatch):
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso())

    resultado = registrar_decisoes([], tenant_id="empresa-a")
    assert resultado.linhas_recebidas == 0
    assert resultado.linhas_gravadas == 0


# ---------------------------------------------------------------------------
# calcular_resultados_decisoes (pura, sem Supabase)
# ---------------------------------------------------------------------------
def _vendas_constantes(sku: str, inicio: str, n_dias: int, quantidade: float) -> pd.DataFrame:
    datas = pd.date_range(inicio, periods=n_dias, freq="D")
    return pd.DataFrame({"data": datas, "sku": sku, "quantidade": quantidade})


def test_calcular_resultados_decisoes_sem_ruptura_bate_com_a_conta_manual():
    vendas = _vendas_constantes("SKU_X", "2026-01-01", n_dias=10, quantidade=5.0)
    decisao = {"id": 1, "sku": "SKU_X", "criado_em": "2026-01-01T00:00:00+00:00"}
    hoje = pd.Timestamp("2026-01-11")

    resultados = calcular_resultados_decisoes([decisao], vendas, {"SKU_X": 1000.0}, hoje)

    assert len(resultados) == 1
    r = resultados[0]
    assert r["id"] == 1
    assert r["resultado_vendeu_qtd"] == pytest.approx(50.0)
    assert r["resultado_rompeu"] is False
    assert r["resultado_sobrou_qtd"] == pytest.approx(1000.0)


def test_calcular_resultados_decisoes_detecta_ruptura():
    vendas = _vendas_constantes("SKU_X", "2026-01-01", n_dias=10, quantidade=5.0)
    decisao = {"id": 1, "sku": "SKU_X", "criado_em": "2026-01-01T00:00:00+00:00"}
    hoje = pd.Timestamp("2026-01-11")

    resultados = calcular_resultados_decisoes([decisao], vendas, {"SKU_X": 0.0}, hoje)

    r = resultados[0]
    assert r["resultado_rompeu"] is True
    assert r["resultado_sobrou_qtd"] == 0.0


def test_calcular_resultados_decisoes_ignora_sku_sem_estoque_atual_informado():
    vendas = _vendas_constantes("SKU_X", "2026-01-01", n_dias=10, quantidade=5.0)
    decisao = {"id": 1, "sku": "SKU_FORA_DO_UPLOAD", "criado_em": "2026-01-01T00:00:00+00:00"}
    hoje = pd.Timestamp("2026-01-11")

    resultados = calcular_resultados_decisoes([decisao], vendas, {"SKU_X": 100.0}, hoje)
    assert resultados == []


def test_calcular_resultados_decisoes_ignora_janela_ainda_nao_passada():
    vendas = _vendas_constantes("SKU_X", "2026-01-01", n_dias=10, quantidade=5.0)
    decisao = {"id": 1, "sku": "SKU_X", "criado_em": "2026-01-11T00:00:00+00:00"}
    hoje = pd.Timestamp("2026-01-11")  # mesmo dia -> janela vazia

    resultados = calcular_resultados_decisoes([decisao], vendas, {"SKU_X": 100.0}, hoje)
    assert resultados == []


# ---------------------------------------------------------------------------
# fechar_resultado_decisoes (Supabase falso)
# ---------------------------------------------------------------------------
def test_fechar_resultado_decisoes_sem_supabase_levanta_erro(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)

    with pytest.raises(HistoricoIndisponivel):
        fechar_resultado_decisoes(pd.DataFrame(columns=["data", "sku", "quantidade"]), {}, pd.Timestamp("2026-01-11"), tenant_id="empresa-a")


def test_fechar_resultado_decisoes_grava_resultado_via_client_falso(monkeypatch):
    armazenamento = {
        "decisoes_compra": [
            {"id": 1, "sku": "SKU_X", "criado_em": "2026-01-01T00:00:00+00:00", "resultado_calculado_em": None},
            {"id": 2, "sku": "SKU_Y", "criado_em": "2026-01-10T00:00:00+00:00", "resultado_calculado_em": "2026-01-05T00:00:00+00:00"},
        ]
    }
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso(armazenamento))

    vendas = _vendas_constantes("SKU_X", "2026-01-01", n_dias=10, quantidade=5.0)
    hoje = pd.Timestamp("2026-01-11")

    resultado = fechar_resultado_decisoes(vendas, {"SKU_X": 1000.0}, hoje, tenant_id="empresa-a")

    assert resultado.decisoes_avaliadas == 1  # só a decisão 1 está aberta (is null)
    assert resultado.decisoes_atualizadas == 1
    linha_atualizada = next(l for l in armazenamento["decisoes_compra"] if l["id"] == 1)
    assert linha_atualizada["resultado_vendeu_qtd"] == pytest.approx(50.0)
    assert linha_atualizada["resultado_rompeu"] is False


# ---------------------------------------------------------------------------
# obter_painel_aprendizado
# ---------------------------------------------------------------------------
def test_obter_painel_aprendizado_sem_supabase_levanta_erro(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)

    with pytest.raises(HistoricoIndisponivel):
        obter_painel_aprendizado(tenant_id="empresa-a")


def test_obter_painel_aprendizado_sem_nenhuma_decisao_fica_zerado(monkeypatch):
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso({"decisoes_compra": []}))

    painel = obter_painel_aprendizado(tenant_id="empresa-a")
    assert painel["total_decisoes"] == 0
    assert painel["taxa_aceitacao_geral"] is None
    assert painel["por_categoria"] == []


def test_obter_painel_aprendizado_agrega_taxa_aceitacao_e_motivo(monkeypatch):
    linhas = [
        {"decisao": "aceitou", "categoria": "Eletrônicos", "motivo": None},
        {"decisao": "aceitou", "categoria": "Eletrônicos", "motivo": None},
        {"decisao": "recusou", "categoria": "Eletrônicos", "motivo": "preco"},
        {"decisao": "ajustou", "categoria": "Casa", "motivo": "demanda_diferente_da_prevista"},
    ]
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso({"decisoes_compra": linhas}))

    painel = obter_painel_aprendizado(tenant_id="empresa-a")

    assert painel["total_decisoes"] == 4
    assert painel["taxa_aceitacao_geral"] == pytest.approx(0.5)

    eletronicos = next(c for c in painel["por_categoria"] if c["categoria"] == "Eletrônicos")
    assert eletronicos["total_decisoes"] == 3
    assert eletronicos["taxa_aceitacao"] == pytest.approx(2 / 3)

    motivo_preco = next(m for m in painel["por_motivo"] if m["motivo"] == "preco")
    assert motivo_preco["contagem"] == 1
    assert motivo_preco["percentual_dos_desvios"] == pytest.approx(0.5)  # 1 de 2 desvios (recusou+ajustou)


def test_obter_painel_aprendizado_calcula_erro_previsao_realizado_separado_por_grupo(monkeypatch):
    linhas = [
        {
            "decisao": "aceitou", "categoria": "A", "motivo": None,
            "previsao_demanda_diaria": 10.0, "criado_em": "2026-01-01T00:00:00+00:00",
            "resultado_calculado_em": "2026-01-11T00:00:00+00:00", "resultado_vendeu_qtd": 100.0,
        },
        {
            "decisao": "ajustou", "categoria": "A", "motivo": "demanda_diferente_da_prevista",
            "previsao_demanda_diaria": 10.0, "criado_em": "2026-01-01T00:00:00+00:00",
            "resultado_calculado_em": "2026-01-11T00:00:00+00:00", "resultado_vendeu_qtd": 50.0,
        },
    ]
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso({"decisoes_compra": linhas}))

    painel = obter_painel_aprendizado(tenant_id="empresa-a")
    erro_aceitou = next(e for e in painel["erro_previsao_realizado"] if e["grupo"] == "aceitou")
    erro_corrigiu = next(e for e in painel["erro_previsao_realizado"] if e["grupo"] == "corrigiu")

    assert erro_aceitou["n_decisoes_fechadas"] == 1
    assert erro_aceitou["erro_medio_percentual"] == pytest.approx(0.0)  # previsão 10*10=100, vendeu 100
    assert erro_corrigiu["n_decisoes_fechadas"] == 1
    assert erro_corrigiu["erro_medio_percentual"] == pytest.approx(0.5)  # previsão 100, vendeu 50


# ---------------------------------------------------------------------------
# Exportação (3.6)
# ---------------------------------------------------------------------------
def test_exportar_decisoes_jsonl_sem_supabase_levanta_erro(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)

    with pytest.raises(HistoricoIndisponivel):
        exportar_decisoes_jsonl(tenant_id="empresa-a")


def test_exportar_decisoes_csv_sem_supabase_levanta_erro(monkeypatch):
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)

    with pytest.raises(HistoricoIndisponivel):
        exportar_decisoes_csv(tenant_id="empresa-a")


def test_exportar_decisoes_jsonl_formato(monkeypatch):
    linhas = [
        {"id": 1, "sku": "SKU_X", "decisao": "aceitou", "fatores_previsao": {"demanda_base": 10.0}},
        {"id": 2, "sku": "SKU_Y", "decisao": "recusou", "fatores_previsao": None},
    ]
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso({"decisoes_compra": linhas}))

    conteudo = exportar_decisoes_jsonl(tenant_id="empresa-a")

    linhas_decodificadas = [json.loads(l) for l in conteudo.decode("utf-8").splitlines()]
    assert len(linhas_decodificadas) == 2
    assert linhas_decodificadas[0]["sku"] == "SKU_X"
    assert linhas_decodificadas[0]["fatores_previsao"] == {"demanda_base": 10.0}


def test_exportar_decisoes_csv_formato(monkeypatch):
    linhas = [{"id": 1, "sku": "SKU_X", "decisao": "aceitou", "fatores_previsao": {"demanda_base": 10.0}}]
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso({"decisoes_compra": linhas}))

    conteudo = exportar_decisoes_csv(tenant_id="empresa-a")

    texto = conteudo.decode("utf-8-sig")
    assert "sku" in texto.splitlines()[0]
    assert "SKU_X" in texto
    assert "demanda_base" in texto


def test_exportar_decisoes_csv_sem_nenhuma_decisao_devolve_vazio(monkeypatch):
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso({"decisoes_compra": []}))

    conteudo = exportar_decisoes_csv(tenant_id="empresa-a")
    assert conteudo == b""


# ---------------------------------------------------------------------------
# Isolamento entre empresas (tenant_id vem sempre do usuário autenticado)
# ---------------------------------------------------------------------------


def test_registrar_decisoes_ignora_tenant_id_enviado_pelo_navegador(monkeypatch):
    armazenamento: dict = {}
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso(armazenamento))

    registrar_decisoes([_decisao_valida(tenant_id="empresa-b")], tenant_id="empresa-a")

    assert armazenamento["decisoes_compra"][0]["tenant_id"] == "empresa-a"


def test_painel_e_exportacao_nunca_mostram_decisoes_de_outra_empresa(monkeypatch):
    armazenamento = {
        "decisoes_compra": [
            {"tenant_id": "empresa-a", "sku": "SKU_A", "decisao": "aceitou", "categoria": "X", "motivo": None},
            {"tenant_id": "empresa-b", "sku": "SKU_B", "decisao": "recusou", "categoria": "X", "motivo": "preco"},
        ]
    }
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso(armazenamento))

    painel = obter_painel_aprendizado(tenant_id="empresa-a")
    exportado = exportar_decisoes_jsonl(tenant_id="empresa-a").decode("utf-8")

    assert painel["total_decisoes"] == 1
    assert "SKU_A" in exportado and "SKU_B" not in exportado


def test_fechar_resultado_nunca_altera_decisao_de_outra_empresa(monkeypatch):
    armazenamento = {
        "decisoes_compra": [
            {"id": 1, "tenant_id": "empresa-b", "sku": "SKU_X", "criado_em": "2026-01-01T00:00:00+00:00",
             "resultado_calculado_em": None},
        ]
    }
    monkeypatch.setattr(decisoes, "_obter_client", lambda: _ClientFalso(armazenamento))
    vendas = pd.DataFrame({"data": pd.to_datetime(["2026-01-05"]), "sku": ["SKU_X"], "quantidade": [3]})

    resultado = fechar_resultado_decisoes(vendas, {"SKU_X": 10.0}, pd.Timestamp("2026-01-20"), tenant_id="empresa-a")

    assert resultado.decisoes_avaliadas == 0
    assert armazenamento["decisoes_compra"][0]["resultado_calculado_em"] is None
