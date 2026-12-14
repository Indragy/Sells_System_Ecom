"""Item 0: rotas pesadas não podem enfileirar pedidos na mesma instância.

Com `async def` e trabalho síncrono (ler planilha, calcular, chamar a IA), o
laço de eventos atendia um pedido por vez: 10 usuários simultâneos levavam
10x o tempo de 1 (auditoria_100usuarios/RELATORIO.md). Com `def`, o FastAPI
roda cada pedido numa thread e eles andam juntos.
"""

from __future__ import annotations

import asyncio
import sys
import time
from pathlib import Path

import httpx
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "api"))

from tests.test_api_chat import _arquivos  # noqa: E402

N = 4
ATRASO_S = 0.6


@pytest.fixture
def calculo_lento(monkeypatch):
    import rotas.chat as rota_chat

    original = rota_chat.analisar_skus

    def lento(*a, **k):
        time.sleep(ATRASO_S)  # simula cálculo/IA síncronos de um pedido pesado
        return original(*a, **k)

    monkeypatch.setattr(rota_chat, "analisar_skus", lento)
    # Cada pedido é de uma conta diferente (o cabeçalho vira o tenant): a
    # trava de 1 chat por conta (item 3) não entra neste teste.
    from auth import Usuario

    monkeypatch.setattr(rota_chat, "_usuario_assinante", lambda a: Usuario(id=a or "x", email=None, tenant_id=a or "x"))
    for var in ("ANTHROPIC_API_KEY", "SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY"):
        monkeypatch.delenv(var, raising=False)


def _rotas_pesadas_sao_sincronas():
    import inspect

    import rotas.analises as a
    import rotas.chat as c
    import rotas.historico as h

    return {
        f.__name__: inspect.iscoroutinefunction(f)
        for f in (
            c.chat,
            a.backtest,
            a.backtest_comparativo,
            a.exportar,
            h.registrar_decisoes_endpoint,
            h.fechar_resultado_decisoes_endpoint,
        )
    }


def test_rotas_pesadas_sao_def_e_nao_async():
    assert not any(_rotas_pesadas_sao_sincronas().values())


def test_pedidos_simultaneos_de_chat_andam_juntos(calculo_lento):
    from index import app

    async def rodar():
        transporte = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transporte, base_url="http://teste") as cliente:
            inicio = time.perf_counter()
            respostas = await asyncio.gather(
                *(
                    cliente.post(
                        "/api/chat",
                        data={"message": "lista de compras"},
                        files=_arquivos(),
                        headers={"Authorization": f"conta-{i}"},
                    )
                    for i in range(N)
                )
            )
            return time.perf_counter() - inicio, respostas

    duracao, respostas = asyncio.run(rodar())
    assert all(r.status_code == 200 for r in respostas), [r.text[:200] for r in respostas]
    # Em fila seriam >= N * ATRASO_S (2,4 s). Juntos, perto de 1 ATRASO_S.
    assert duracao < N * ATRASO_S * 0.6, f"{N} pedidos levaram {duracao:.2f}s: estão em fila"


def test_mesma_conta_tem_um_chat_por_vez(calculo_lento):
    """Item 3: a mesma conta não abre 2 chats (nem 2 análises) ao mesmo tempo."""
    from index import app

    async def rodar():
        transporte = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transporte, base_url="http://teste") as cliente:
            return await asyncio.gather(
                *(
                    cliente.post(
                        "/api/chat",
                        data={"message": "lista de compras"},
                        files=_arquivos(),
                        headers={"Authorization": "conta-unica"},
                    )
                    for _ in range(N)
                )
            )

    respostas = asyncio.run(rodar())
    codigos = sorted(r.status_code for r in respostas)
    assert codigos == [200] + [429] * (N - 1), codigos
    assert all(r.json()["motivo"] == "chat_em_andamento" for r in respostas if r.status_code == 429)
