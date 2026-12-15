"""Item 6: fila de análises com upload direto ao Storage (Supabase falso em memória)."""

from __future__ import annotations

import sys
import threading
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "api")]

import fila_analises  # noqa: E402


class _Resp:
    def __init__(self, data):
        self.data = data

    def execute(self):  # rpc(...) devolve algo com .execute(), como o supabase-py
        return self


class _Consulta:
    def __init__(self, banco, nome):
        self.banco, self.nome, self.filtros, self.op, self.valores = banco, nome, [], "select", None

    def select(self, *_):
        return self

    def insert(self, linha):
        self.op, self.valores = "insert", linha
        return self

    def update(self, valores):
        self.op, self.valores = "update", valores
        return self

    def eq(self, campo, valor):
        self.filtros.append(lambda l, c=campo, v=valor: l.get(c) == v)
        return self

    def in_(self, campo, valores):
        self.filtros.append(lambda l, c=campo, v=tuple(valores): l.get(c) in v)
        return self

    def execute(self):
        with self.banco.trava:
            linhas = self.banco.tabelas.setdefault(self.nome, [])
            if self.op == "insert":
                linhas.append({"tentativas": 0, **self.valores})
                return _Resp([self.valores])
            alvo = [l for l in linhas if all(f(l) for f in self.filtros)]
            if self.op == "update":
                for l in alvo:
                    l.update(self.valores)
            return _Resp([dict(l) for l in alvo])


class _Bucket:
    def __init__(self, banco):
        self.banco = banco

    def create_signed_upload_url(self, caminho):
        self.banco.links.append(caminho)
        return {"signed_url": f"https://storage.exemplo/upload/{caminho}?token=t", "path": caminho}

    def download(self, caminho):
        return self.banco.arquivos[caminho]

    def remove(self, caminhos):
        for c in caminhos:
            self.banco.arquivos.pop(c, None)


class _Banco:
    def __init__(self):
        self.tabelas, self.arquivos, self.links, self.trava = {}, {}, [], threading.Lock()
        self.storage = type("S", (), {"from_": lambda _s, nome: _Bucket(self)})()

    def table(self, nome):
        return _Consulta(self, nome)

    def rpc(self, nome, _args):
        assert nome == "pegar_job_analise"
        with self.trava:  # como o "for update skip locked": um job para cada um
            for linha in sorted(self.tabelas.get("analise_jobs", []), key=lambda l: l.get("criado_em", "")):
                if linha["status"] == "pendente":
                    linha.update(status="processando", tentativas=linha["tentativas"] + 1)
                    return _Resp([dict(linha)])
        return _Resp([])


@pytest.fixture
def banco(monkeypatch):
    import historico

    b = _Banco()
    monkeypatch.setattr(historico, "_obter_client", lambda: b)
    return b


def _enviar(banco, tenant, arquivos: dict[str, bytes]) -> str:
    job = fila_analises.criar_job(tenant, list(arquivos))
    for up, conteudo in zip(job["uploads"], arquivos.values(), strict=True):
        banco.arquivos[up["caminho"]] = conteudo  # o navegador faria o PUT no link assinado
    fila_analises.iniciar_job(tenant, job["job_id"])
    return job["job_id"]


def _planilhas():
    return {n: (RAIZ / "data" / n).read_bytes() for n in ("vendas.csv", "estoque.csv", "fornecedores.csv")}


def test_fluxo_completo_upload_fila_resultado_e_arquivos_apagados(banco):
    job_id = _enviar(banco, "loja-a", _planilhas())
    assert all(c.startswith(f"loja-a/{job_id}/") for c in banco.links)
    assert fila_analises.rodar_trabalhador() == {"concluida": 1}
    estado = fila_analises.status_job("loja-a", job_id)
    assert estado["status"] == "concluida" and estado["resultado"]["total_skus"] > 0
    assert banco.arquivos == {}  # arquivos brutos apagados depois do cálculo


def test_outra_conta_nao_ve_nem_inicia_o_job(banco):
    job = fila_analises.criar_job("loja-a", ["vendas.csv"])
    with pytest.raises(fila_analises.PedidoInvalido):
        fila_analises.iniciar_job("loja-b", job["job_id"])
    with pytest.raises(fila_analises.PedidoInvalido):
        fila_analises.status_job("loja-b", job["job_id"])


def test_nome_de_arquivo_perigoso_e_tipo_errado(banco):
    job = fila_analises.criar_job("loja-a", ["../../outra-loja/vendas.csv"])
    assert job["uploads"][0]["caminho"].startswith(f"loja-a/{job['job_id']}/0_vendas.csv")
    with pytest.raises(fila_analises.PedidoInvalido):
        fila_analises.criar_job("loja-a", ["planilha.exe"])
    with pytest.raises(fila_analises.PedidoInvalido):
        fila_analises.criar_job("loja-a", ["a.csv"] * 6)


def test_uma_analise_por_vez_por_conta(banco):
    _enviar(banco, "loja-a", _planilhas())
    with pytest.raises(fila_analises.PedidoInvalido, match="em andamento"):
        fila_analises.criar_job("loja-a", ["vendas.csv"])
    fila_analises.criar_job("loja-b", ["vendas.csv"])  # outra conta segue


def test_arquivo_de_20_mb_aceito_e_acima_recusado(banco, monkeypatch):
    monkeypatch.setattr(fila_analises, "_calcular", lambda c, t: {"total_skus": len(c)})
    vinte_mb = b"x" * fila_analises.MAX_BYTES_ARQUIVO
    ok = _enviar(banco, "loja-a", {"vendas.csv": vinte_mb})
    fila_analises.rodar_trabalhador()
    assert fila_analises.status_job("loja-a", ok)["status"] == "concluida"
    grande = _enviar(banco, "loja-a", {"vendas.csv": vinte_mb + b"x"})
    fila_analises.rodar_trabalhador()
    estado = fila_analises.status_job("loja-a", grande)
    assert estado["status"] == "erro" and "20 MB" in estado["erro"]


def test_planilha_errada_vira_erro_claro(banco):
    job_id = _enviar(banco, "loja-a", {"vendas.csv": b"a,b\n1,2\n"})
    fila_analises.rodar_trabalhador()
    estado = fila_analises.status_job("loja-a", job_id)
    assert estado["status"] == "erro" and "identifiquei" in estado["erro"]


def test_cinco_trabalhadores_ao_mesmo_tempo_nao_pegam_o_mesmo_job(banco, monkeypatch):
    processados = []
    monkeypatch.setattr(fila_analises, "_calcular", lambda c, t: processados.append(t) or {"total_skus": 1})
    for i in range(5):
        _enviar(banco, f"loja-{i}", {"vendas.csv": b"x"})
    threads = [threading.Thread(target=fila_analises.rodar_trabalhador) for _ in range(5)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert sorted(processados) == [f"loja-{i}" for i in range(5)]


def test_rotas(banco, monkeypatch):
    from index import app

    monkeypatch.setattr(fila_analises, "rodar_trabalhador", lambda *a, **k: {})  # o trabalhador roda à parte
    c = TestClient(app)
    r = c.post("/api/analises/jobs", json={"arquivos": ["vendas.csv", "estoque.csv", "fornecedores.csv"]})
    assert r.status_code == 200, r.text
    job = r.json()
    assert len(job["uploads"]) == 3 and job["max_bytes"] == 20 * 1024 * 1024
    assert c.post(f"/api/analises/jobs/{job['job_id']}/iniciar").json()["status"] == "pendente"
    assert c.get(f"/api/analises/jobs/{job['job_id']}").json()["status"] == "pendente"
    assert c.get("/api/analises/jobs/nao-e-uuid").status_code == 404
    assert c.post("/api/analises/jobs", json={"arquivos": "x"}).status_code == 400
    assert c.get("/api/interno/trabalhador-analises").status_code == 401


def test_rota_da_fila_nao_le_planilha_so_o_trabalhador_le():
    """Item 8: planilha grande só é aberta no trabalhador (prazo e memória
    próprios), nunca na requisição do usuário."""
    from pathlib import Path

    import rotas.fila as rota

    fonte = Path(rota.__file__).read_text(encoding="utf-8")
    for proibido in ("import ingest", "from ingest", "import pandas", "read_csv", "read_excel", "extrair_arquivos_zip"):
        assert proibido not in fonte
