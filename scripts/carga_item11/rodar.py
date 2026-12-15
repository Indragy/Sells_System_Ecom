"""Teste de carga de aceite do item 11, no ambiente substituto.

Uso: python scripts/carga_item11/rodar.py [--workers 3] [--latencia-ia 0]

Sobe Redis local + Supabase falso (apoio.py) e o Alfred real com a IA
simulada (servidor.py, uvicorn com N processos), e roda:
  Fase A: as 3.000 contas sintéticas mandam 1 mensagem cada, 30 por vez;
  Fase B (aceite): 30 conversas simultâneas (5 mensagens cada) + 5 análises
          de 1.000 SKUs ao mesmo tempo.
Mede p50/p95 por tipo, status HTTP (0 respostas 5xx é critério) e o custo
gravado em ia_uso, comparado com a estimativa de 03_unit_economics.md.
Todos os dados e chaves são falsos. Nada sai da máquina.
"""

from __future__ import annotations

import argparse
import asyncio
import gzip
import json
import os
import random
import socket
import statistics
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

import httpx
import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path[:0] = [str(AQUI), str(RAIZ / "auditoria_100usuarios"), str(RAIZ / "src")]

import gerar_planilhas  # noqa: E402
import supabase_falso  # noqa: E402

PERGUNTAS = [
    "Quais itens estão em risco de ruptura?",
    "O que devo comprar esta semana?",
    "Como está o estoque parado?",
    "Qual fornecedor tem o maior prazo?",
    "Resuma a situação da loja.",
]


def _porta() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def pct(valores: list[float], p: float) -> float | None:
    if not valores:
        return None
    v = sorted(valores)
    return round(v[min(len(v) - 1, int(round(p / 100 * (len(v) - 1))))], 3)


def _planilhas_1000_skus() -> list:
    rng = np.random.default_rng(11)
    vendas = gerar_planilhas.vendas(1000, 365, rng, int(3.9 * 1024 * 1024))
    estoque, forn = gerar_planilhas.estoque_e_fornecedores(1000, rng)
    return [
        ("files", ("vendas.csv", vendas.encode(), "text/csv")),
        ("files", ("estoque.csv", estoque.encode(), "text/csv")),
        ("files", ("fornecedores.csv", forn.encode(), "text/csv")),
    ]


def _ip(conta: int) -> str:
    return f"10.{conta // 65000}.{conta // 250 % 250}.{conta % 250 + 1}"


async def _chat(cli: httpx.AsyncClient, conta: int, pergunta: str, arquivos=None, timeout=330, contexto=None) -> dict:
    inicio = time.perf_counter()
    arquivos = list(arquivos or [])
    if contexto is not None:
        # Como o navegador: a análise anterior volta comprimida (gzip).
        arquivos.append(("analysis_context_gz", ("contexto.json.gz", contexto, "application/gzip")))
    try:
        r = await cli.post(
            "/api/chat",
            data={"message": pergunta},
            files=arquivos,
            headers={"Authorization": f"Bearer tok-{conta}", "x-real-ip": _ip(conta)},
            timeout=timeout,
        )
        status, corpo = r.status_code, r.text
    except httpx.HTTPError as exc:
        status, corpo = 0, type(exc).__name__
    return {"conta": conta, "status": status, "s": time.perf_counter() - inicio, "trecho": corpo[:200]}


def _resumo(nome: str, res: list[dict]) -> dict:
    ok = [r["s"] for r in res if r["status"] == 200]
    st = Counter(r["status"] for r in res)
    exemplos = {str(s): next(r["trecho"] for r in res if r["status"] == s) for s in st if s != 200}
    return {
        "fase": nome,
        "pedidos": len(res),
        "status": dict(sorted((str(k), v) for k, v in st.items())),
        "erros_5xx_ou_conexao": sum(v for k, v in st.items() if k >= 500 or k == 0),
        "p50_s": pct(ok, 50),
        "p95_s": pct(ok, 95),
        "max_s": round(max(ok), 3) if ok else None,
        "exemplos_nao_200": exemplos,
    }


async def fase_a(url: str, n_contas: int, concorrencia: int) -> list[dict]:
    sem = asyncio.Semaphore(concorrencia)
    async with httpx.AsyncClient(base_url=url, limits=httpx.Limits(max_connections=concorrencia)) as cli:

        async def um(conta):
            async with sem:
                return await _chat(cli, conta, random.choice(PERGUNTAS))

        return await asyncio.gather(*(um(c) for c in range(n_contas)))


async def preparar_contexto(url: str, conta: int, arquivos) -> dict:
    """Uma análise (fora da medição) para obter o contexto que o navegador
    guarda e reenvia a cada mensagem."""
    async with httpx.AsyncClient(base_url=url) as cli:
        r = await cli.post(
            "/api/chat",
            data={"message": "Gere a lista de compras desta semana."},
            files=arquivos,
            headers={"Authorization": f"Bearer tok-{conta}", "x-real-ip": _ip(conta)},
            timeout=330,
        )
    r.raise_for_status()
    return r.json()["analysis_context"]


def _contexto_da_conta(payload: dict, conta: int) -> bytes:
    """O contexto que a própria conta teria recebido (assinado para ela)."""
    import contexto_assinado

    assinado = contexto_assinado.assinar(payload, f"conta-{conta:05d}")
    return gzip.compress(json.dumps(assinado, ensure_ascii=False).encode())


async def fase_b(
    url: str, n_chats: int, msgs: int, n_analises: int, arquivos, payload, url_analise: str | None = None
) -> tuple[list, list]:
    # Contas com plano de pelo menos 6 mensagens por minuto (as 5 mensagens
    # saem sem pausa, o pior caso) e diferentes entre chats e análises (trava
    # de 1 chat e 1 análise por conta).
    pagas = [c for c in range(1, 3000) if supabase_falso.plano_da_conta(c) in ("essencial", "pro_start", "pro")]
    random.shuffle(pagas)
    contas_chat, contas_analise = pagas[:n_chats], pagas[n_chats : n_chats + n_analises]
    async with httpx.AsyncClient(base_url=url, limits=httpx.Limits(max_connections=n_chats + n_analises + 5)) as cli:

        async def conversa(conta):
            ctx = _contexto_da_conta(payload, conta)
            return [await _chat(cli, conta, PERGUNTAS[i % len(PERGUNTAS)], contexto=ctx) for i in range(msgs)]

        async def analise(conta):
            if url_analise is None:
                return await _chat(cli, conta, "Gere a lista de compras desta semana.", arquivos)
            async with httpx.AsyncClient(base_url=url_analise) as outro:
                return await _chat(outro, conta, "Gere a lista de compras desta semana.", arquivos)

        tarefas_chat = [conversa(c) for c in contas_chat]
        tarefas_analise = [analise(c) for c in contas_analise]
        res = await asyncio.gather(*tarefas_chat, *tarefas_analise)
    chats = [r for lista in res[:n_chats] for r in lista]
    return chats, list(res[n_chats:])


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--workers", type=int, default=3)
    ap.add_argument("--latencia-ia", type=float, default=0.0)
    ap.add_argument("--contas", type=int, default=3000)
    ap.add_argument("--teto-global", type=float, default=1000.0)
    # >0: as análises vão para outro grupo de processos, como na fila do item 6
    # (o trabalhador roda em outra invocação, não na que atende o chat).
    ap.add_argument("--workers-analise", type=int, default=0)
    ap.add_argument("--analises", type=int, default=5)
    ap.add_argument("--saida", default=str(RAIZ / "avaliacao_comercial" / "logs" / "carga_item11.json"))
    args = ap.parse_args()
    random.seed(11)

    apoio = subprocess.Popen([sys.executable, str(AQUI / "apoio.py")], stdout=subprocess.PIPE, text=True)  # noqa: S603
    enderecos = json.loads(apoio.stdout.readline())
    porta = _porta()
    env = {
        **os.environ,
        "SUPABASE_URL": enderecos["supabase"],
        "SUPABASE_ANON_KEY": "anon-falsa-teste-de-carga",
        "SUPABASE_SERVICE_ROLE_KEY": "service-falsa-teste-de-carga",
        "UPSTASH_REDIS_REST_URL": enderecos["upstash"],
        "UPSTASH_REDIS_REST_TOKEN": "token-falso",
        "STRIPE_SECRET_KEY": "sk_test_falsa",
        "STRIPE_PRICE_ID": "price_teste",
        "STRIPE_WEBHOOK_SECRET": "whsec_falsa",
        "ANTHROPIC_API_KEY": "stub-sem-valor",
        "ALFRED_PROXY_CONFIAVEL": "vercel",
        "ALFRED_SEGREDO_CONTEXTO": "segredo-falso-de-teste-de-carga",
        "STUB_LATENCIA_S": str(args.latencia_ia),
        # O padrão (US$ 30/dia) cobre ~1.100 mensagens; 3.000 contas passam
        # disso e o disjuntor bloqueia (falha fechada, comportamento correto).
        # Para medir o custo da carga, o teto é dimensionado aqui.
        "ALFRED_TETO_CUSTO_IA_GLOBAL_DIA_USD": str(args.teto_global),
        "PYTHONPATH": str(AQUI),
    }
    env.pop("ALFRED_MODO_LOCAL", None)
    env.pop("ALFRED_IA_DESLIGADA", None)

    def _subir(porta_: int, workers: int) -> subprocess.Popen:
        return subprocess.Popen(  # noqa: S603
            [
                sys.executable,
                "-m",
                "uvicorn",
                "servidor:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(porta_),
                "--workers",
                str(workers),
                "--log-level",
                "warning",
            ],
            cwd=AQUI,
            env=env,
        )

    servidor = _subir(porta, args.workers)
    servidores = [servidor]
    url_analise = None
    if args.workers_analise > 0:
        porta_analise = _porta()
        servidores.append(_subir(porta_analise, args.workers_analise))
        url_analise = f"http://127.0.0.1:{porta_analise}"
    url = f"http://127.0.0.1:{porta}"
    try:
        for endereco in [url] + ([url_analise] if url_analise else []):
            for _ in range(300):
                try:
                    if httpx.get(endereco + "/api/config", timeout=2).status_code < 500:
                        break
                except httpx.HTTPError:
                    pass
                time.sleep(0.2)
        arquivos = _planilhas_1000_skus()
        resultado = {
            "workers": args.workers,
            "workers_analise": args.workers_analise,
            "latencia_ia_stub_s": args.latencia_ia,
            "contas": args.contas,
        }
        t = time.perf_counter()
        a = asyncio.run(fase_a(url, args.contas, 30))
        resultado["fase_a"] = _resumo("A: 3.000 contas, 1 mensagem cada, 30 por vez", a) | {
            "duracao_s": round(time.perf_counter() - t, 1)
        }
        print(json.dumps(resultado["fase_a"], ensure_ascii=False), flush=True)
        uso_a = len(httpx.get(enderecos["supabase"] + "/__dump", timeout=30).json()["linhas"].get("ia_uso", []))
        resultado["fase_a"]["mensagens_que_chamaram_a_ia"] = uso_a
        os.environ["ALFRED_SEGREDO_CONTEXTO"] = env["ALFRED_SEGREDO_CONTEXTO"]
        payload = asyncio.run(preparar_contexto(url, 2999, arquivos))
        chats, analises = asyncio.run(fase_b(url, 30, 5, args.analises, arquivos, payload, url_analise))
        resultado["fase_b_chat"] = _resumo("B: 30 conversas simultâneas x 5 mensagens", chats)
        resultado["fase_b_analise"] = _resumo("B: 5 análises de 1.000 SKUs ao mesmo tempo", analises)
        print(json.dumps(resultado["fase_b_chat"], ensure_ascii=False), flush=True)
        print(json.dumps(resultado["fase_b_analise"], ensure_ascii=False), flush=True)
        dump = httpx.get(enderecos["supabase"] + "/__dump", timeout=30).json()
        uso = dump["linhas"].get("ia_uso", [])
        contas_b = {r["conta"] for r in chats} | {r["conta"] for r in analises}
        resultado["custo_fase_a"] = _custo(uso[:uso_a])
        resultado["custo_fase_b_chat"] = _custo(
            [
                x
                for x in uso[uso_a:]
                if x["tenant_id"] in {f"conta-{c:05d}" for c in contas_b}
                and int(x["tenant_id"][6:]) not in {r["conta"] for r in analises}
            ]
        )
        resultado["custo_fase_b_analise"] = _custo(
            [x for x in uso[uso_a:] if int(x["tenant_id"][6:]) in {r["conta"] for r in analises}]
        )
        resultado["chamadas_ao_supabase"] = dump["chamadas"]
        for chave in ("custo_fase_a", "custo_fase_b_chat", "custo_fase_b_analise"):
            print(chave, json.dumps(resultado[chave], ensure_ascii=False), flush=True)
        Path(args.saida).parent.mkdir(exist_ok=True)
        Path(args.saida).write_text(json.dumps(resultado, ensure_ascii=False, indent=2))
    finally:
        for proc in [*servidores, apoio]:
            proc.terminate()
        for proc in [*servidores, apoio]:
            proc.wait(10)


def _custo(uso: list[dict]) -> dict:
    por_modelo: dict[str, list] = {}
    for linha in uso:
        por_modelo.setdefault(linha["modelo"], []).append(linha)
    return {
        m: {
            "mensagens": len(ls),
            "chamadas_por_mensagem": round(statistics.mean(x["chamadas"] for x in ls), 2),
            "tokens_entrada_por_mensagem": round(statistics.mean(x["tokens_entrada"] for x in ls)),
            "custo_usd_por_mensagem": round(statistics.mean(x["custo_usd"] or 0 for x in ls), 4),
            "reserva_usd_por_mensagem": round(statistics.mean(x["reserva_usd"] or 0 for x in ls), 4),
        }
        for m, ls in por_modelo.items()
    }


if __name__ == "__main__":
    main()
