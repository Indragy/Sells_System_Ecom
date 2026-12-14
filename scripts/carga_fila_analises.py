"""Carga do item 6: 5 análises de 20 MB ao mesmo tempo, sem estourar 300 s.

Gera planilhas fictícias (vendas.csv de 20 MB, 1.000 SKUs) e roda o cálculo
do trabalhador (fila_analises._calcular) 5 vezes ao mesmo tempo:
- em 5 processos (como 5 instâncias da função na Vercel);
- em 5 threads de 1 processo (pior caso: 1 instância atende as 5).
Mostra o tempo de cada uma e o pico de memória por processo.

Uso: python scripts/carga_fila_analises.py
"""

from __future__ import annotations

import resource
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(RAIZ / "src"), str(RAIZ / "auditoria_100usuarios"), str(RAIZ)]

LIMITE_S = 300


def _arquivos() -> dict[str, bytes]:
    import gerar_planilhas as g
    import numpy as np

    rng = np.random.default_rng(7)
    vendas = g.vendas(1000, 2000, rng, 20 * 1024 * 1024)
    estoque, fornecedores = g.estoque_e_fornecedores(1000, rng)
    return {"vendas.csv": vendas.encode(), "estoque.csv": estoque.encode(), "fornecedores.csv": fornecedores.encode()}


def _uma(i: int) -> tuple[float, float]:
    import fila_analises

    arquivos = _arquivos()
    inicio = time.perf_counter()
    fila_analises._calcular(arquivos, f"loja-{i}")
    pico_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    return time.perf_counter() - inicio, pico_mb


def main() -> int:
    tamanho = len(_arquivos()["vendas.csv"]) / 1024 / 1024
    print(f"vendas.csv: {tamanho:.1f} MB; limite por análise: {LIMITE_S} s")
    ok = True
    for nome, executor in (("5 processos", ProcessPoolExecutor), ("5 threads, 1 processo", ThreadPoolExecutor)):
        inicio = time.perf_counter()
        with executor(max_workers=5) as ex:
            resultados = list(ex.map(_uma, range(5)))
        total = time.perf_counter() - inicio
        tempos = ", ".join(f"{t:.1f}" for t, _ in resultados)
        pico = max(p for _, p in resultados)
        print(f"{nome}: cada análise (s) = [{tempos}]; total {total:.1f} s; pico de memória {pico:.0f} MB")
        ok &= all(t < LIMITE_S for t, _ in resultados)
    print("RESULTADO:", "PASSOU" if ok else "FALHOU")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
