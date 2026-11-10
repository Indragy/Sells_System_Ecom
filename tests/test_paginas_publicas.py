"""Páginas públicas: apresentação (/), app (/app), ajuda, modelos de
planilha, imagem de compartilhamento, robots e sitemap."""
from __future__ import annotations

import io
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import index  # noqa: E402
import pytest
from fastapi.testclient import TestClient

from ingest import carregar_dados  # noqa: E402


@pytest.fixture(autouse=True)
def _url(monkeypatch):
    monkeypatch.setenv("ALFRED_URL_PUBLICA", "https://alfred.exemplo.com.br")


def _cliente():
    return TestClient(index.app, raise_server_exceptions=False)


def test_inicio_e_a_pagina_de_apresentacao_com_previa_para_compartilhar():
    pagina = _cliente().get("/").text
    assert "<title>Alfred — Inteligência de compras para e-commerce</title>" in pagina
    assert '<meta property="og:image" content="https://alfred.exemplo.com.br/og.png">' in pagina
    assert '<link rel="canonical" href="https://alfred.exemplo.com.br/">' in pagina
    assert 'href="/app"' in pagina
    assert "{{" not in pagina


def test_o_app_fica_em_barra_app():
    resposta = _cliente().get("/app")
    assert resposta.status_code == 200
    assert "/auth.js" in resposta.text


def test_imagem_de_compartilhamento_e_png_1200x630():
    resposta = _cliente().get("/og.png")
    assert resposta.headers["content-type"] == "image/png"
    largura, altura = int.from_bytes(resposta.content[16:20], "big"), int.from_bytes(resposta.content[20:24], "big")
    assert (largura, altura) == (1200, 630)


def test_robots_e_sitemap_apontam_para_o_endereco_publico():
    robots = _cliente().get("/robots.txt").text
    assert "Disallow: /api/" in robots and "Sitemap: https://alfred.exemplo.com.br/sitemap.xml" in robots
    sitemap = _cliente().get("/sitemap.xml").text
    for caminho in ("/", "/ajuda", "/termos", "/privacidade"):
        assert f"<loc>https://alfred.exemplo.com.br{caminho}</loc>" in sitemap


def test_ajuda_publica_com_modelos_e_perguntas():
    pagina = _cliente().get("/ajuda").text
    assert "<title>Ajuda — Alfred</title>" in pagina
    for trecho in ("/modelos/vendas.csv", "/modelos/estoque.csv", "/modelos/fornecedores.csv", "Perguntas frequentes"):
        assert trecho in pagina


def test_modelos_de_planilha_baixam_e_sao_lidos_pelo_alfred_sem_rejeicao():
    cliente = _cliente()
    arquivos = []
    for nome in ("vendas.csv", "estoque.csv", "fornecedores.csv"):
        resposta = cliente.get(f"/modelos/{nome}")
        assert resposta.status_code == 200
        assert "attachment" in resposta.headers["content-disposition"]
        buffer = io.BytesIO(resposta.content)
        buffer.name = nome
        arquivos.append(buffer)
    dados = carregar_dados(*arquivos)
    assert dados.linhas_rejeitadas == []
    assert len(dados.vendas) == 2


@pytest.mark.parametrize("nome", ["../api/index.py", "..%2Fapi%2Findex.py", "outro.csv", "index.html"])
def test_rota_de_modelos_nunca_serve_outro_arquivo(nome):
    assert _cliente().get(f"/modelos/{nome}").status_code == 404
