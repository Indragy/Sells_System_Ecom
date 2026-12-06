"""Teste de carga do /api/chat (upload das 3 planilhas + pergunta).

Uso: python carga.py --usuarios 25 --tamanho pequeno --pid <pid do servidor> [--url ...]
Cada usuário simulado tem um IP próprio (x-real-ip) e começa ao mesmo tempo.
Mede latência (p50/p95/p99), status, e CPU/memória do processo do servidor (/proc).
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import statistics
import time
from pathlib import Path

import httpx

AQUI = Path(__file__).resolve().parent
TICKS = os.sysconf("SC_CLK_TCK")


def arquivos(tamanho: str) -> list:
    pasta = AQUI / "dados" / tamanho
    if tamanho == "zip":
        return [("files", ("planilhas.zip", (pasta / "planilhas.zip").read_bytes(), "application/zip"))]
    return [
        ("files", (n, (pasta / n).read_bytes(), "text/csv")) for n in ("vendas.csv", "estoque.csv", "fornecedores.csv")
    ]


def proc(pid: int) -> tuple[float, int]:
    """(segundos de CPU acumulados, RSS em MB)."""
    campos = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
    cpu = (int(campos[11]) + int(campos[12])) / TICKS
    rss = int(campos[21]) * os.sysconf("SC_PAGE_SIZE") / 1024 / 1024
    return cpu, rss


def pct(valores: list[float], p: float) -> float:
    if not valores:
        return float("nan")
    v = sorted(valores)
    return v[min(len(v) - 1, int(round(p / 100 * (len(v) - 1))))]


async def um_usuario(cliente: httpx.AsyncClient, url: str, n: int, corpo: list, timeout: float) -> dict:
    inicio = time.perf_counter()
    try:
        r = await cliente.post(
            url + "/api/chat",
            data={"message": "Gere a lista de compras desta semana."},
            files=corpo,
            headers={"x-real-ip": f"10.0.{n // 250}.{n % 250 + 1}"},
            timeout=timeout,
        )
        dur = time.perf_counter() - inicio
        ok = r.status_code == 200 and "reply" in r.text
        return {"status": r.status_code, "s": dur, "ok": ok, "trecho": "" if ok else r.text[:160]}
    except Exception as exc:  # noqa: BLE001
        return {"status": type(exc).__name__, "s": time.perf_counter() - inicio, "ok": False, "trecho": str(exc)[:160]}


async def monitorar(pid: int, parar: asyncio.Event, amostras: list) -> None:
    anterior = proc(pid)
    t_ant = time.perf_counter()
    while not parar.is_set():
        await asyncio.sleep(0.5)
        atual, agora = proc(pid), time.perf_counter()
        amostras.append({"cpu_pct": 100 * (atual[0] - anterior[0]) / (agora - t_ant), "rss_mb": atual[1]})
        anterior, t_ant = atual, agora


async def rodar(args) -> dict:
    corpo = arquivos(args.tamanho)
    parar, amostras = asyncio.Event(), []
    limites = httpx.Limits(max_connections=args.usuarios + 10, max_keepalive_connections=0)
    async with httpx.AsyncClient(limits=limites) as cliente:
        mon = asyncio.create_task(monitorar(args.pid, parar, amostras)) if args.pid else None
        t0 = time.perf_counter()
        res = await asyncio.gather(
            *(um_usuario(cliente, args.url, i, corpo, args.timeout) for i in range(args.usuarios))
        )
        total = time.perf_counter() - t0
        parar.set()
        if mon:
            await mon
    lat_ok = [r["s"] for r in res if r["ok"]]
    todas = [r["s"] for r in res]
    status = {}
    for r in res:
        status[str(r["status"])] = status.get(str(r["status"]), 0) + 1
    return {
        "usuarios": args.usuarios,
        "tamanho": args.tamanho,
        "ok": len(lat_ok),
        "erro_pct": round(100 * (1 - len(lat_ok) / len(res)), 1),
        "status": status,
        "p50_s": round(pct(todas, 50), 2),
        "p95_s": round(pct(todas, 95), 2),
        "p99_s": round(pct(todas, 99), 2),
        "max_s": round(max(todas), 2),
        "media_s": round(statistics.mean(todas), 2),
        "acima_de_60s": sum(1 for s in todas if s > 60),
        "duracao_total_s": round(total, 1),
        "cpu_pct_max": round(max((a["cpu_pct"] for a in amostras), default=0), 0),
        "rss_mb_max": round(max((a["rss_mb"] for a in amostras), default=0), 0),
        "exemplos_erro": list({r["trecho"] for r in res if not r["ok"]})[:3],
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--usuarios", type=int, default=25)
    ap.add_argument("--tamanho", default="pequeno", choices=("pequeno", "medio", "maximo", "zip"))
    ap.add_argument("--url", default="http://127.0.0.1:8020")
    ap.add_argument("--pid", type=int, default=0)
    ap.add_argument("--timeout", type=float, default=600)
    resumo = asyncio.run(rodar(ap.parse_args()))
    print(json.dumps(resumo, ensure_ascii=False))


if __name__ == "__main__":
    main()
