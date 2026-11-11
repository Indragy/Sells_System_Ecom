"""Avaliação da busca da base de conhecimento (RAG).

Métricas por pergunta (nível de documento: acerto quando um trecho de um
documento esperado aparece): recall@5, MRR e tempo de busca (p95).
Uso: python avaliacao/rag/avaliar.py [ajuste|reservado|todos]
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))

import rag  # noqa: E402

CASOS = json.loads((Path(__file__).parent / "casos.json").read_text(encoding="utf-8"))


def avaliar(conjunto: str = "reservado", k: int = 5) -> dict:
    casos = [c for c in CASOS if conjunto == "todos" or c["conjunto"] == conjunto]
    acertos, reciprocos, tempos, erros = 0, [], [], []
    for caso in casos:
        inicio = time.perf_counter()
        resultado = rag.buscar(caso["pergunta"], k=k)
        tempos.append((time.perf_counter() - inicio) * 1000)
        docs = [t.documento for t, _ in resultado]
        posicao = next((i + 1 for i, d in enumerate(docs) if d in caso["documentos"]), None)
        if posicao:
            acertos += 1
            reciprocos.append(1 / posicao)
        else:
            reciprocos.append(0.0)
            erros.append((caso["id"], caso["pergunta"], docs[:3]))
    tempos.sort()
    return {
        "conjunto": conjunto,
        "n": len(casos),
        "recall_at_5": acertos / len(casos),
        "mrr": sum(reciprocos) / len(casos),
        "p95_ms": tempos[int(0.95 * (len(tempos) - 1))],
        "erros": erros,
    }


if __name__ == "__main__":
    r = avaliar(sys.argv[1] if len(sys.argv) > 1 else "reservado")
    print(f"{r['conjunto']}: n={r['n']} recall@5={r['recall_at_5']:.2f} MRR={r['mrr']:.2f} p95={r['p95_ms']:.1f} ms")
    for e in r["erros"]:
        print("  ERRO", e)
