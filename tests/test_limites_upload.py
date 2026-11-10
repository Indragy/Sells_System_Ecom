"""Achado 9 da auditoria de 10/11/2026: o limite de 2 MB por arquivo barrava
um e-commerce com alguns meses de vendas. Na Vercel cada envio cabe em
~4,5 MB, então: até 4 MB por arquivo e, compactado em .zip, planilhas de
até 40 MB descompactados — com mensagem ensinando a compactar."""
from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import index  # noqa: E402

ESTOQUE = "sku,produto,estoque_atual\nA,Fone,10\n"
FORN = "sku,fornecedor,lead_time_dias,quantidade_minima_pedido,custo_unitario\nA,F1,15,10,20.0\n"


def _vendas_grandes(megas: float) -> bytes:
    linha = "2026-10-01,A,Shopee,2,50.00\n"
    n = int(megas * 1024 * 1024 / len(linha))
    return ("data,sku,canal,quantidade,preco_unitario\n" + linha * n).encode()


def _post(arquivos):
    return TestClient(index.app, raise_server_exceptions=False).post(
        "/api/chat", data={"message": "oi"}, files=[("files", a) for a in arquivos])


def test_arquivo_de_3_mb_e_aceito():
    r = _post([("vendas.csv", _vendas_grandes(3)), ("estoque.csv", ESTOQUE.encode()), ("fornecedores.csv", FORN.encode())])
    assert r.status_code == 200, r.text[:200]


def test_arquivo_grande_demais_ensina_a_compactar():
    r = _post([("vendas.csv", _vendas_grandes(5)), ("estoque.csv", ESTOQUE.encode()), ("fornecedores.csv", FORN.encode())])
    assert r.status_code == 400
    assert ".zip" in r.json()["detail"]


def test_zip_com_planilha_de_20_mb_descompactada_e_aceito():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("vendas.csv", _vendas_grandes(20))
        zf.writestr("estoque.csv", ESTOQUE)
        zf.writestr("fornecedores.csv", FORN)
    assert len(buffer.getvalue()) < 4 * 1024 * 1024
    r = _post([("planilhas.zip", buffer.getvalue())])
    assert r.status_code == 200, r.text[:200]
    assert "excede" not in r.json()["reply"]
