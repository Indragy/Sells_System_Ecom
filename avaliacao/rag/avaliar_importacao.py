"""Recall@5 e MRR só das perguntas de importação (ids I..) da prova do RAG.
Uso: python avaliacao/rag/avaliar_importacao.py"""
from __future__ import annotations

import avaliar

avaliar.CASOS = [c for c in avaliar.CASOS if c["id"].startswith("I")]

if __name__ == "__main__":
    for conjunto in ("ajuste", "reservado", "todos"):
        r = avaliar.avaliar(conjunto)
        print(f"{conjunto}: n={r['n']} recall@5={r['recall_at_5']:.2f} MRR={r['mrr']:.2f}")
