"""Base dos adaptadores de marketplace: retentativa em 429/5xx, renovação
de token em 401 e mapeamento de SKU — com transporte falso, sem rede."""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from fontes.marketplaces.base import (  # noqa: E402
    ClienteApi,
    Credenciais,
    ErroMarketplace,
    IntegracaoIndisponivel,
    MapaSku,
    Resposta,
)


def _cliente(respostas, renovar=None):
    vistos = []

    def transporte(metodo, url, params, cabecalhos, corpo):
        vistos.append((metodo, url, dict(params), cabecalhos["Authorization"]))
        return respostas.pop(0)

    esperas = []
    c = ClienteApi("https://api.exemplo", Credenciais("tok1", "ref1", renovar), transporte=transporte, dormir=esperas.append)
    return c, vistos, esperas


def test_429_espera_o_retry_after_e_tenta_de_novo():
    c, vistos, esperas = _cliente([Resposta(429, {"Retry-After": "3"}, {}), Resposta(200, {}, {"ok": 1})])
    assert c.pedir("GET", "/x", {"a": 1}) == {"ok": 1}
    assert esperas == [3.0] and len(vistos) == 2 and vistos[0][1] == "https://api.exemplo/x"


def test_5xx_seguidos_desistem_com_erro_claro():
    c, _, esperas = _cliente([Resposta(503, {}, {})] * 4)
    with pytest.raises(ErroMarketplace, match="4 tentativas"):
        c.pedir("GET", "/x")
    assert esperas == [1.0, 2.0, 4.0]


def test_401_renova_o_token_uma_vez():
    c, vistos, _ = _cliente([Resposta(401, {}, {}), Resposta(200, {}, [])], renovar=lambda r: ("tok2", "ref2", 3600))
    assert c.pedir("GET", "/x") == []
    assert [v[3] for v in vistos] == ["Bearer tok1", "Bearer tok2"]
    assert "tok2" not in repr(c.credenciais) and "ref2" not in repr(c.credenciais)  # nunca em log


def test_401_sem_como_renovar_pede_para_conectar_de_novo():
    c, _, _ = _cliente([Resposta(401, {}, {})])
    with pytest.raises(IntegracaoIndisponivel):
        c.pedir("GET", "/x")


def test_4xx_vira_erro_sem_expor_resposta():
    c, _, _ = _cliente([Resposta(404, {}, {"segredo": "x"})])
    with pytest.raises(ErroMarketplace) as exc:
        c.pedir("GET", "/x")
    assert "segredo" not in str(exc.value)


def test_mapa_de_sku():
    mapa = MapaSku.de_planilha(pd.DataFrame({"sku_marketplace": ["MLB-1"], "sku": ["FONE-01"]}))
    assert mapa.interno("MLB-1", "a") == "FONE-01"
    assert mapa.interno("OUTRO", "b") == "OUTRO"
    assert mapa.interno("", "anuncio-3") is None and mapa.sem_sku == ["anuncio-3"]
