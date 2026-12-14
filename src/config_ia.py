"""Configuração da IA num lugar só: modelo, tempos limite, retentativas e
tabela de preços para o custo estimado de cada execução.

Trocar de modelo = mudar a variável de ambiente ALFRED_MODELO_IA (ou a
antiga ANTHROPIC_MODEL), sem mexer em código. O padrão continua o modelo
com que o Alfred foi testado pelo dono.
"""

from __future__ import annotations

import os

# Modelo padrão: Claude Sonnet 5 — ID válido e em serviço (o sucessor,
# "claude-sonnet-5-5", custa o mesmo; trocar exige testar a resposta de
# novo, por isso não é feito em silêncio).
MODELO_TESTADO = "claude-sonnet-5"
# Modelo barato usado quando a conta passa do orçamento de IA do plano
# (src/orcamento_ia.py). Preço na tabela abaixo.
MODELO_ECONOMICO = (os.environ.get("ALFRED_MODELO_IA_ECONOMICO") or "claude-haiku-5-5").strip()


def modelo_configurado() -> str:
    return (os.environ.get("ALFRED_MODELO_IA") or os.environ.get("ANTHROPIC_MODEL") or MODELO_TESTADO).strip()


# Tempos limite por chamada à IA (segundos). O SDK, sem isso, espera até 10
# minutos — numa rede travada o usuário ficava olhando o "digitando...".
TIMEOUT_SEGUNDOS_CHAT = float(os.environ.get("ALFRED_TIMEOUT_IA_CHAT", "25"))
TIMEOUT_SEGUNDOS_RELATORIO = float(os.environ.get("ALFRED_TIMEOUT_IA_RELATORIO", "90"))
# Retentativas automáticas do SDK (erro de rede, 429, 5xx), com espera
# crescente. O tempo total no pior caso é timeout x (retentativas + 1), por
# isso o orçamento de tempo do pedido (api/index.py) também é conferido.
MAX_RETENTATIVAS_IA = int(os.environ.get("ALFRED_RETENTATIVAS_IA", "1"))

# Orçamento de tempo de UM pedido ao servidor (ler planilhas + calcular +
# IA + responder). Fica bem abaixo do maxDuration de vercel.json (300 s, por causa da fila de análises) para
# sobrar tempo de devolver a resposta só com as contas antes de a Vercel
# cortar a função. Ver docs/OPERACAO.md.
ORCAMENTO_SEGUNDOS_PEDIDO = float(os.environ.get("ALFRED_ORCAMENTO_SEGUNDOS", "50"))
# Abaixo disto não vale a pena chamar a IA: sai direto a resposta calculada.
MINIMO_SEGUNDOS_PARA_IA = 5.0


def planejar_chamada(restante: float, timeout_padrao: float) -> tuple[float, int] | None:
    """Tempo limite e nº de retentativas que CABEM no tempo restante do
    pedido. None = não há tempo para chamar a IA."""
    if restante < MINIMO_SEGUNDOS_PARA_IA:
        return None
    timeout = min(timeout_padrao, restante)
    retentativas = MAX_RETENTATIVAS_IA if timeout * (MAX_RETENTATIVAS_IA + 1) <= restante else 0
    return timeout, retentativas


# Preço em dólar por milhão de tokens: (entrada, saída, leitura de cache,
# escrita de cache). Fonte: tabela pública de preços da Anthropic,
# consultada em 10/11/2026. Usado só para ESTIMAR o custo no registro —
# a cobrança real é a da fatura da Anthropic.
PRECOS_USD_POR_MILHAO: dict[str, tuple[float, float, float, float]] = {
    "claude-sonnet-5": (2.00, 10.00, 0.20, 2.50),
    "claude-sonnet-5-5": (2.00, 10.00, 0.10, 2.50),
    "claude-haiku-5-5": (0.10, 0.50, 0.01, 0.125),
    "claude-opus-5-5": (4.00, 20.00, 0.20, 5.00),
}


def novo_registro_uso(modelo: str) -> dict:
    return {
        "modelo": modelo,
        "chamadas": 0,
        "tokens_entrada": 0,
        "tokens_saida": 0,
        "tokens_cache_leitura": 0,
        "tokens_cache_escrita": 0,
        "custo_estimado_usd": 0.0,
        "ia_falhou": False,
        "motivo_falha": None,
        "resposta_descartada_pela_conferencia": False,
    }


def somar_uso(registro: dict, usage) -> None:
    """Soma o `usage` de uma resposta da Anthropic ao registro da execução
    (uma execução pode ter várias chamadas, por causa das ferramentas)."""
    if usage is None:
        return

    def _n(nome: str) -> int:
        valor = getattr(usage, nome, 0)
        return int(valor) if isinstance(valor, (int, float)) else 0

    registro["chamadas"] += 1
    registro["tokens_entrada"] += _n("input_tokens")
    registro["tokens_saida"] += _n("output_tokens")
    registro["tokens_cache_leitura"] += _n("cache_read_input_tokens")
    registro["tokens_cache_escrita"] += _n("cache_creation_input_tokens")
    precos = PRECOS_USD_POR_MILHAO.get(registro["modelo"])
    if precos is None:
        registro["custo_estimado_usd"] = None  # modelo fora da tabela: não inventa preço
        return
    entrada, saida, leitura, escrita = precos
    registro["custo_estimado_usd"] = round(
        (
            registro["tokens_entrada"] * entrada
            + registro["tokens_saida"] * saida
            + registro["tokens_cache_leitura"] * leitura
            + registro["tokens_cache_escrita"] * escrita
        )
        / 1_000_000,
        6,
    )
