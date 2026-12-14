"""Item 3 (portão G4): orçamento de IA por conta.

Critério: "sem Redis, nenhuma chamada de IA sai; teste de estresse mostra gasto
<= 20% do preço; custo medido por mensagem registrado".

Os cenários rodam duas vezes: na memória (modo local) e num Redis de verdade
(redis-server local atrás de um servidor que fala o protocolo REST do
Upstash, tests/redis_local.py), para o script Lua ser testado de fato.
"""

from __future__ import annotations

import random
import sys
import threading
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

import ai_report  # noqa: E402
import orcamento_ia as oi  # noqa: E402
from tests import redis_local  # noqa: E402
from tests.test_api_chat import _arquivos  # noqa: E402

MODELO = "claude-sonnet-5"


@pytest.fixture(scope="module")
def redis_servidor():
    if not redis_local.disponivel():
        pytest.skip("redis-server não instalado")
    servidor = redis_local.RedisLocal()
    yield servidor
    servidor.parar()


@pytest.fixture(params=["memoria", "redis"])
def backend(request, monkeypatch):
    for v in ("ALFRED_IA_DESLIGADA", "ALFRED_TETO_CUSTO_IA_GLOBAL_DIA_USD", "ALFRED_CAMBIO_USD_BRL"):
        monkeypatch.delenv(v, raising=False)
    if request.param == "redis":
        servidor = request.getfixturevalue("redis_servidor")
        servidor.limpar()
        servidor.desligado = False
        monkeypatch.setenv("UPSTASH_REDIS_REST_URL", servidor.url)
        monkeypatch.setenv("UPSTASH_REDIS_REST_TOKEN", "token-ficticio-de-teste")
        monkeypatch.setenv("ALFRED_MODO_LOCAL", "0")  # com Redis, nada de memória
        yield servidor
    else:
        monkeypatch.delenv("UPSTASH_REDIS_REST_URL", raising=False)
        monkeypatch.delenv("UPSTASH_REDIS_REST_TOKEN", raising=False)
        monkeypatch.setenv("ALFRED_MODO_LOCAL", "1")
        yield None


def _plano(monkeypatch, nome, **cotas):
    monkeypatch.setattr(oi, "plano_da_conta", lambda t: nome)
    if cotas:
        monkeypatch.setitem(oi.PLANOS, nome, {**oi.PLANOS[nome], **cotas})


def _uma(tenant, custo=None, e_analise=False):
    d = oi.autorizar(tenant, e_analise=e_analise, modelo_principal=MODELO)
    if d.liberada:
        oi.encerrar(tenant, d, d.reserva_usd if custo is None else custo, chamou_ia=True)
    else:
        oi.encerrar(tenant, d, None, chamou_ia=False)
    return d


def _teto_usd(plano):
    return oi.orcamento_mensal_brl(plano) / oi.cambio_usd_brl()


# ------------------------------------------------------------ falha fechada


def test_sem_redis_e_fora_do_modo_local_a_ia_nao_e_chamada(monkeypatch):
    for v in ("UPSTASH_REDIS_REST_URL", "UPSTASH_REDIS_REST_TOKEN"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setenv("ALFRED_MODO_LOCAL", "0")
    d = oi.autorizar("loja-1", e_analise=False, modelo_principal=MODELO)
    assert d.liberada is False and d.motivo == "sem_redis" and d.resposta_bloqueio is None


def test_redis_fora_do_ar_bloqueia_a_ia(backend, monkeypatch):
    if backend is None:
        pytest.skip("só com Redis")
    backend.desligado = True
    d = oi.autorizar("loja-1", e_analise=False, modelo_principal=MODELO)
    assert d.liberada is False and d.motivo == "sem_redis"


def test_rota_de_chat_sem_redis_nao_chama_a_ia(monkeypatch):
    """Pela rota inteira: chave da IA presente, sem Redis, fora do modo local
    (login trocado por um usuário fixo) -> 200 só com as contas, 0 chamadas."""
    import rotas.chat as rota_chat
    from auth import Usuario

    for v in ("UPSTASH_REDIS_REST_URL", "UPSTASH_REDIS_REST_TOKEN", "SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "teste-ficticio")
    chamadas = []
    monkeypatch.setattr(ai_report, "_criar_cliente", lambda *a, **k: chamadas.append(1))
    monkeypatch.setattr(rota_chat, "_usuario_assinante", lambda a: Usuario(id="u", email=None, tenant_id="loja-x"))
    from index import app

    cliente = TestClient(app)
    monkeypatch.setenv("ALFRED_MODO_LOCAL", "0")  # depois de subir o app (o app exige login fora do modo local)
    r = cliente.post("/api/chat", data={"message": "lista de compras"}, files=_arquivos())
    assert r.status_code == 200, r.text[:300]
    assert chamadas == []
    assert r.json()["uso_ia"]["motivo_falha"] == "sem_redis"
    assert "controle de custo" in r.json()["reply"]


def test_chave_geral_desliga_a_ia(backend, monkeypatch):
    monkeypatch.setenv("ALFRED_IA_DESLIGADA", "1")
    d = oi.autorizar("loja-1", e_analise=False, modelo_principal=MODELO)
    assert not d.liberada and d.motivo == "ia_desligada"


# ------------------------------------------------------------ cotas e travas


def test_mensagem_com_mais_de_4000_caracteres_e_recusada():
    from index import app

    r = TestClient(app).post("/api/chat", data={"message": "a" * 4001})
    assert r.status_code == 413 and r.json()["motivo"] == "mensagem_longa"
    assert not oi.mensagem_longa("a" * 4000)


def test_cota_de_mensagens_por_dia(backend, monkeypatch):
    _plano(monkeypatch, "recruta", msgs_minuto=100)
    assert all(_uma("loja-1", 0.0).liberada for _ in range(3))
    d = _uma("loja-1", 0.0)
    assert d.motivo == "cota_mensagens_dia" and d.resposta_bloqueio
    assert _uma("loja-2", 0.0).liberada  # outra conta não é afetada


def test_limite_por_minuto(backend, monkeypatch):
    _plano(monkeypatch, "essencial")
    resultados = [_uma("loja-1", 0.0).motivo for _ in range(7)]
    assert resultados[:6] == [None] * 6 and resultados[6] == "limite_por_minuto"


def test_cota_de_analises_por_dia(backend, monkeypatch):
    _plano(monkeypatch, "cabo")
    assert _uma("loja-1", 0.0, e_analise=True).liberada
    assert _uma("loja-1", 0.0, e_analise=True).liberada
    assert _uma("loja-1", 0.0, e_analise=True).motivo == "cota_analises_dia"
    assert _uma("loja-1", 0.0, e_analise=False).liberada  # mensagem sem planilha segue


def test_um_chat_e_uma_analise_por_vez_por_conta(backend, monkeypatch):
    _plano(monkeypatch, "pro")
    primeira = oi.autorizar("loja-1", e_analise=True, modelo_principal=MODELO)
    assert primeira.liberada
    segunda = oi.autorizar("loja-1", e_analise=False, modelo_principal=MODELO)
    assert segunda.motivo == "chat_em_andamento" and segunda.resposta_bloqueio
    assert oi.autorizar("loja-2", e_analise=True, modelo_principal=MODELO).liberada  # outra conta anda
    oi.encerrar("loja-1", primeira, 0.01, chamou_ia=True)
    assert oi.autorizar("loja-1", e_analise=False, modelo_principal=MODELO).liberada  # trava solta


# ------------------------------------------------------------ orçamento


def test_faixas_80_100_e_teto(backend, monkeypatch):
    _plano(monkeypatch, "cabo", msgs_dia=10_000, msgs_minuto=10_000)
    teto = _teto_usd("cabo")
    orcamento = teto / (1 + oi.FOLGA_HAIKU)
    reserva = oi.reserva_usd(MODELO)

    def gasto(valor):
        chave = oi._chaves("loja-1")[0]
        atual = oi.gasto_mes_usd("loja-1")
        oi._executar([["INCRBYFLOAT", chave, valor - atual]])

    gasto(0.5 * orcamento)
    d = _uma("loja-1", 0.0)
    assert d.modelo == MODELO and d.aviso is None

    gasto(0.85 * orcamento)
    d = _uma("loja-1", 0.0)
    assert d.modelo == MODELO and "%" in (d.aviso or "")

    gasto(orcamento - reserva / 2)  # o principal não cabe mais: só Haiku
    d = _uma("loja-1", 0.0)
    assert d.modelo == oi.MODELO_ECONOMICO and "econômico" in d.aviso

    gasto(teto - oi.reserva_usd(oi.MODELO_ECONOMICO) / 2)  # nem o Haiku cabe: só as contas
    d = _uma("loja-1", 0.0)
    assert not d.liberada and d.motivo == "orcamento_esgotado" and d.resposta_bloqueio is None


def test_recruta_tem_teto_de_1_real():
    assert oi.orcamento_mensal_brl("recruta") == 1.0
    assert oi.orcamento_mensal_brl("cabo") == pytest.approx(59 * 0.20)
    assert oi.orcamento_mensal_brl("pro") == pytest.approx(497 * 0.20)


def test_disjuntor_global(backend, monkeypatch):
    _plano(monkeypatch, "pro")
    monkeypatch.setenv("ALFRED_TETO_CUSTO_IA_GLOBAL_DIA_USD", "0.10")
    assert _uma("loja-1", 0.098).liberada
    d = _uma("loja-2", 0.0)  # outra conta, mas o teto é de todas somadas
    assert not d.liberada and d.motivo == "disjuntor_global" and d.resposta_bloqueio is None


def test_custo_desconhecido_cobra_a_reserva_inteira(backend, monkeypatch):
    _plano(monkeypatch, "pro")
    d = oi.autorizar("loja-1", e_analise=False, modelo_principal=MODELO)
    oi.encerrar("loja-1", d, None, chamou_ia=True)
    assert oi.gasto_mes_usd("loja-1") == pytest.approx(d.reserva_usd)
    d = oi.autorizar("loja-1", e_analise=False, modelo_principal=MODELO)
    oi.encerrar("loja-1", d, 0.5, chamou_ia=False)  # IA não rodou: devolve tudo
    assert oi.gasto_mes_usd("loja-1") == pytest.approx(d.reserva_usd)


def test_reservas_simultaneas_nao_passam_do_teto(backend, monkeypatch):
    """Sem a trava por conta (chamada direta ao script), 40 reservas ao mesmo
    tempo na mesma conta: o total reservado nunca passa do teto."""
    _plano(monkeypatch, "recruta")
    teto = _teto_usd("recruta")
    rp, rh = oi.reserva_usd(MODELO), oi.reserva_usd(oi.MODELO_ECONOMICO)
    args = [rp, rh, teto / 1.25, teto, 0, 10**6, 10**6, "0", 10**6, 86400]
    resultados = []

    def reservar():
        resultados.append(oi._executar([["EVALRESERVAR", *oi._chaves("loja-1"), *args]])[0])

    threads = [threading.Thread(target=reservar) for _ in range(40)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert oi.gasto_mes_usd("loja-1") <= teto + 1e-9
    assert sum(1 for r in resultados if r[0] == "bloqueado") > 0


def test_estresse_um_mes_de_uso_fica_dentro_de_20_por_cento_do_preco(backend, monkeypatch):
    """Cada plano usado sem parar (cotas abertas), custo real sorteado entre
    30% e 100% da reserva: o gasto do mês nunca passa de 20% do preço."""
    rnd = random.Random(42)
    for plano in oi.PLANOS:
        _plano(monkeypatch, plano, msgs_dia=10**6, msgs_minuto=10**6, analises_dia=10**6)
        tenant = f"estresse-{plano}"
        mensagens = 0
        while True:
            d = oi.autorizar(tenant, e_analise=False, modelo_principal=MODELO)
            if not d.liberada:
                oi.encerrar(tenant, d, None, chamou_ia=False)
                break
            oi.encerrar(tenant, d, d.reserva_usd * rnd.uniform(0.3, 1.0), chamou_ia=True)
            mensagens += 1
            assert mensagens < 5000
        gasto_brl = oi.gasto_mes_usd(tenant) * oi.cambio_usd_brl()
        assert gasto_brl <= oi.orcamento_mensal_brl(plano) + 1e-6, plano
        assert mensagens > 0


# ------------------------------------------------------------ teto por mensagem e registro


def test_rodadas_de_ferramenta_param_no_teto_da_mensagem(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "teste-ficticio")
    chamadas = []

    def criar(*a, **k):
        def create(**kw):
            chamadas.append(1)
            return SimpleNamespace(
                stop_reason="tool_use",
                content=[SimpleNamespace(type="tool_use", name="x", id=f"t{len(chamadas)}", input={})],
                usage=SimpleNamespace(
                    input_tokens=20_000, output_tokens=1500, cache_read_input_tokens=0, cache_creation_input_tokens=0
                ),
            )

        return SimpleNamespace(messages=SimpleNamespace(create=create))

    monkeypatch.setattr(ai_report, "_criar_cliente", criar)
    from tests.test_validador_ia import _payload_real

    uso: dict = {}
    teto = oi.reserva_usd(MODELO)
    ai_report.gerar_resposta_chat("oi", _payload_real(), False, uso=uso, modelo=MODELO, teto_custo_usd=teto)
    assert uso["motivo_falha"] == "teto_custo_mensagem"
    assert uso["custo_estimado_usd"] <= teto
    assert len(chamadas) == 1


def test_uso_vai_para_a_tabela_ia_uso(monkeypatch):
    linhas = []

    class Tabela:
        def insert(self, linha):
            linhas.append(linha)
            return SimpleNamespace(execute=lambda: None)

    import historico

    monkeypatch.setattr(historico, "_obter_client", lambda: SimpleNamespace(table=lambda nome: Tabela()))
    d = oi.Decisao(liberada=True, modelo=MODELO, plano="cabo", reserva_usd=0.08)
    oi.registrar_uso(
        "loja-1",
        d,
        {"modelo": MODELO, "chamadas": 1, "tokens_entrada": 100, "tokens_saida": 20, "custo_estimado_usd": 0.0004},
    )
    assert linhas == [
        {
            "tenant_id": "loja-1",
            "plano": "cabo",
            "modelo": MODELO,
            "chamadas": 1,
            "tokens_entrada": 100,
            "tokens_saida": 20,
            "tokens_cache_leitura": 0,
            "tokens_cache_escrita": 0,
            "custo_usd": 0.0004,
            "reserva_usd": 0.08,
        }
    ]
    oi.registrar_uso("loja-1", d, {"chamadas": 0})  # sem chamada, sem linha
    assert len(linhas) == 1
