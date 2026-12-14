"""Teste de aceite do roteador (item 5): 60 perguntas, Haiku contra Sonnet.

Critério do plano: 0 número diferente das ferramentas e >= 90% de concordância.
Se falhar, o Haiku fica restrito a Recruta e Cabo (padrão de
ALFRED_HAIKU_PLANOS, src/roteador_ia.py), e é assim que o código já vem.

Definições:
- "número diferente das ferramentas": a conferência do Alfred
  (ai_report._conferir_resposta_ia) trocou a resposta da IA pela versão
  determinística (`resposta_descartada_pela_conferencia`). Tem de ser 0 nas
  60 respostas do Haiku.
- "concordância": para a mesma pergunta, Haiku e Sonnet tomam a mesma decisão
  (gerar ou não os documentos, mesmo período de histórico) e citam os mesmos
  SKUs (Jaccard >= 0,5, ou nenhum SKU nos dois).

Dados: só os fictícios de data/. Precisa de ANTHROPIC_API_KEY (chave de teste
com limite de gasto). Sem chave, escreve "não verificado" e sai com código 2.
Custo estimado: 120 chamadas, ~US$ 1 a 3 (não verificado).

Uso: python eval/aceite_roteador/aceite.py
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path[:0] = [str(RAIZ), str(RAIZ / "src")]

SKUS = ["SKU001", "SKU002", "SKU003", "SKU004", "SKU005", "SKU006", "SKU008", "SKU010", "SKU011", "SKU016"]
MODELOS = ["qual o estoque do {s}?", "quantas unidades do {s} devo comprar?", "o {s} está em ruptura?",
           "qual o fornecedor do {s}?", "quando acaba o estoque do {s}?", "me explica a sugestão para o {s}"]
GERAIS = ["me mande a lista de compras", "quais SKUs estão parados?", "resumo da semana", "o que comprar primeiro?",
          "quanto vou gastar nas compras sugeridas?", "faturamento do mês passado"]


def perguntas() -> list[str]:
    lista = [m.format(s=s) for s in SKUS for m in MODELOS][:54] + GERAIS
    assert len(lista) == 60
    return lista


def _skus(texto: str) -> set[str]:
    return set(re.findall(r"SKU\d{3}", texto or ""))


def main() -> int:
    saida = AQUI / "resultado.md"
    if not os.environ.get("ANTHROPIC_API_KEY"):
        saida.write_text("# Aceite do roteador\n\n**Não verificado**: sem ANTHROPIC_API_KEY de teste neste ambiente.\n")
        print("não verificado: sem ANTHROPIC_API_KEY")
        return 2

    import ai_report
    from config_ia import MODELO_ECONOMICO, modelo_configurado
    from tests.test_validador_ia import _payload_real

    payload = _payload_real()
    linhas, divergentes, descartadas, custo = [], 0, 0, 0.0
    for pergunta in perguntas():
        res = {}
        for modelo in (modelo_configurado(), MODELO_ECONOMICO):
            uso: dict = {}
            reply, docs, periodo, _ = ai_report.gerar_resposta_chat(pergunta, payload, False, modelo=modelo, uso=uso)
            res[modelo] = (reply, bool(docs), periodo, uso)
            custo += uso.get("custo_estimado_usd") or 0
        s, h = res[modelo_configurado()], res[MODELO_ECONOMICO]
        a, b = _skus(s[0]), _skus(h[0])
        jaccard = 1.0 if not a and not b else len(a & b) / len(a | b)
        concorda = s[1] == h[1] and s[2] == h[2] and jaccard >= 0.5
        divergentes += not concorda
        descartadas += bool(h[3].get("resposta_descartada_pela_conferencia"))
        linhas.append({"pergunta": pergunta, "concorda": concorda, "jaccard": round(jaccard, 2),
                       "haiku_descartada": h[3].get("resposta_descartada_pela_conferencia")})
    concordancia = 1 - divergentes / 60
    passou = descartadas == 0 and concordancia >= 0.90
    (AQUI / "resultado.json").write_text(json.dumps(linhas, ensure_ascii=False, indent=1))
    saida.write_text(
        f"# Aceite do roteador\n\nHaiku com número diferente das ferramentas: {descartadas} (meta 0)\n\n"
        f"Concordância Haiku x principal: {concordancia:.1%} (meta >= 90%)\n\nCusto medido: US$ {custo:.4f}\n\n"
        f"Resultado: {'PASSOU' if passou else 'FALHOU: manter ALFRED_HAIKU_PLANOS=recruta,cabo'}\n"
    )
    print(saida.read_text())
    return 0 if passou else 1


if __name__ == "__main__":
    sys.exit(main())
