"""Parâmetros financeiros por canal: padrão sem taxa inventada, validação,
gravação por empresa e a API GET/PUT /api/parametros."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import pytest
from fastapi.testclient import TestClient

import parametros_financeiros as pf


@pytest.fixture(autouse=True)
def _armazenamento_local(tmp_path, monkeypatch):
    monkeypatch.setenv("ALFRED_DIR_DADOS_LOCAIS", str(tmp_path))
    monkeypatch.delenv("SUPABASE_URL", raising=False)
    monkeypatch.delenv("SUPABASE_SERVICE_ROLE_KEY", raising=False)


def test_padrao_tem_os_tres_canais_e_nenhuma_taxa_inventada():
    p = pf.carregar("empresa-a")
    assert set(p["canais"]) == {"Shopee", "Mercado Livre", "Loja própria"}
    for canal in p["canais"].values():
        assert all(v is None for v in canal.values())
    assert all(v is None for v in p["limites"].values())


def test_custos_do_canal_avisa_cada_lacuna():
    custos, lacunas = pf.custos_do_canal(pf.carregar("x"), "Shopee")
    assert custos.comissao_percentual == 0
    assert any("comissao_percentual" in lacuna for lacuna in lacunas)
    _, lacunas = pf.custos_do_canal(pf.carregar("x"), "Canal Novo")
    assert "não configurado" in lacunas[0]


def test_salvar_e_carregar_por_empresa():
    p = pf.carregar("empresa-a")
    p["canais"]["Shopee"]["comissao_percentual"] = 14
    p["limites"]["margem_minima_percentual"] = 15
    pf.salvar("empresa-a", p)
    assert pf.carregar("empresa-a")["canais"]["Shopee"]["comissao_percentual"] == 14
    assert pf.carregar("empresa-a")["limites"]["margem_minima_percentual"] == 15
    # outra empresa não vê
    assert pf.carregar("empresa-b")["canais"]["Shopee"]["comissao_percentual"] is None
    custos, lacunas = pf.custos_do_canal(pf.carregar("empresa-a"), "Shopee")
    assert custos.comissao_percentual == 14
    assert not any("comissao_percentual" in lacuna for lacuna in lacunas)


@pytest.mark.parametrize(
    "ajuste",
    [
        lambda p: p["canais"]["Shopee"].__setitem__("comissao_percentual", 150),
        lambda p: p["canais"]["Shopee"].__setitem__("embalagem", -1),
        lambda p: p["limites"].__setitem__("caixa_minimo", "muito"),
        lambda p: p["canais"].__setitem__("", {}),
    ],
)
def test_validacao_recusa_valores_absurdos(ajuste):
    p = pf.carregar("x")
    ajuste(p)
    with pytest.raises(pf.ParametrosInvalidos):
        pf.validar(p)


def test_caixa_atual_pode_ser_negativo_e_campos_desconhecidos_somem():
    p = pf.carregar("x")
    p["caixa"]["caixa_atual"] = -500
    p["inventado"] = {"x": 1}
    limpo = pf.validar(p)
    assert limpo["caixa"]["caixa_atual"] == -500
    assert "inventado" not in limpo


def test_api_parametros_le_e_salva():
    from index import app

    cliente = TestClient(app)
    p = cliente.get("/api/parametros").json()
    p["canais"]["Mercado Livre"]["comissao_percentual"] = 16
    r = cliente.put("/api/parametros", json=p)
    assert r.status_code == 200
    assert cliente.get("/api/parametros").json()["canais"]["Mercado Livre"]["comissao_percentual"] == 16
    p["canais"]["Mercado Livre"]["comissao_percentual"] = 300
    r = cliente.put("/api/parametros", json=p)
    assert r.status_code == 422
    assert "percentual" in r.json()["detail"]
