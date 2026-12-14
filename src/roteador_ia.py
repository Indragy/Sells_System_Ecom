"""Roteador de modelo (item 5): Haiku para pergunta simples, Sonnet para o resto.

Regras:
- O LLM nunca calcula: todo número vem das ferramentas e do cálculo em Python
  e é conferido depois (ai_report._conferir_resposta_ia). O roteador só
  escolhe quem ESCREVE o texto.
- Haiku só quando a mensagem é curta, sem planilha nova e sem pedido de
  raciocínio (estratégia, negociação, "por que", comparação, plano).
- Até o teste de aceite de 60 perguntas passar (eval/aceite_roteador/), o
  Haiku vale só para os planos em ALFRED_HAIKU_PLANOS (padrão: recruta,cabo),
  como manda o plano: "se falhar, restringir Haiku a Recruta e Cabo".
- ALFRED_ROTEADOR_IA=0 desliga o roteador (sempre o modelo configurado).
"""

from __future__ import annotations

import os
import re
import unicodedata

from config_ia import MODELO_ECONOMICO, modelo_configurado

MAX_CARACTERES_SIMPLES = 280
_PEDE_RACIOCINIO = re.compile(
    r"\b(por ?que|porque|estrateg|negoci|compar|plano|planej|simul|cenari|explic|analis|"
    r"devo|vale a pena|melhor|risco|margem|promoc|black ?friday|natal|fornecedor)",
)


def _normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto or "").encode("ascii", "ignore").decode()
    return sem_acento.lower()


def planos_com_haiku() -> set[str]:
    bruto = os.environ.get("ALFRED_HAIKU_PLANOS")
    if bruto is None:
        bruto = "recruta,cabo"
    return {p.strip() for p in bruto.split(",") if p.strip()}


def mensagem_simples(mensagem: str, tem_planilhas: bool) -> bool:
    if tem_planilhas or len(mensagem or "") > MAX_CARACTERES_SIMPLES:
        return False
    return not _PEDE_RACIOCINIO.search(_normalizar(mensagem))


def escolher_modelo(plano: str, mensagem: str, tem_planilhas: bool) -> str:
    principal = modelo_configurado()
    if os.environ.get("ALFRED_ROTEADOR_IA", "1") == "0":
        return principal
    if plano in planos_com_haiku() and mensagem_simples(mensagem, tem_planilhas):
        return MODELO_ECONOMICO
    return principal
