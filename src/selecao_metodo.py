"""Método de previsão escolhido por SKU pelo menor erro recente (item 10, G9).

Para cada SKU, os candidatos dão a taxa diária para o horizonte da compra:

- ``media_12_semanas``: média dos últimos 84 dias sem os dias de evento do
  calendário, vezes o efeito dos eventos que caem no horizonte (o mesmo
  ``fator_eventos_no_horizonte`` da análise). É o padrão.
- ``media_4_semanas``: o mesmo com 28 dias (reage mais rápido a mudança).
- ``motor_alfred`` (opcional, `taxa_motor`): a taxa da análise recalculada em
  cada data passada. A análise não o passa (custo 2x sem ganho no backtest);
  sem histórico para avaliar, ela fica com o motor como antes.
- ``ano_anterior``: os mesmos 30 dias de 364 dias atrás (mesmo dia da semana)
  vezes a razão entre as últimas 8 semanas e as mesmas 8 do ano anterior
  (limitada a 0,5–2,0). Só com 1 ano e 2 meses de histórico.

Erro recente: em 6 datas passadas (30, 45, …, 105 dias antes de hoje), cada
candidato prevê os 30 dias seguintes só com o que sabia até ali; soma-se o
erro absoluto contra o realizado. Fica o padrão, a menos que outro candidato
tenha errado pelo menos 20% menos (margem contra trocar por sorte).

Medido em ``avaliacao_comercial/backtest_previsao.py`` (dados sintéticos).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

import forecast

HORIZONTE_AVALIACAO_DIAS = 30
N_ORIGENS = 6
PASSO_ORIGENS_DIAS = 15
MIN_ORIGENS = 2
MARGEM_TROCA = 0.8  # outro candidato precisa errar <= 80% do erro do padrão
PADRAO = "media_12_semanas"
JANELA_SERIE_DIAS = HORIZONTE_AVALIACAO_DIAS + PASSO_ORIGENS_DIAS * (N_ORIGENS - 1) + 364 + 56 + 1

NOMES = {
    "media_12_semanas": "média das últimas 12 semanas (sem dias de evento) × eventos no horizonte",
    "media_4_semanas": "média das últimas 4 semanas (sem dias de evento) × eventos no horizonte",
    "motor_alfred": "motor de previsão do Alfred (tendência, sazonalidade, piso/teto e eventos)",
    "ano_anterior": "mesmo período do ano anterior, ajustado pelo nível das últimas 8 semanas",
}


@dataclass
class Escolha:
    metodo: str
    taxa_diaria: float
    erros: dict[str, float | None] = field(default_factory=dict)
    origens: int = 0


def _media_sem_evento(valores: np.ndarray, evento: np.ndarray) -> float | None:
    if valores.size == 0:
        return None
    ok = ~evento
    return float(valores[ok].mean()) if ok.any() else float(valores.mean())


def candidatos(
    valores: np.ndarray,
    evento: np.ndarray,
    inicio: int,
    pos: int,
    fator: float,
    taxa_motor: float | None,
) -> dict[str, float | None]:
    """Taxa diária de cada candidato na posição `pos` (a origem), usando só
    `valores[:pos]`. `inicio`: posição da primeira venda do SKU; antes dela os
    valores são 0 e não contam como histórico."""
    if pos <= inicio:
        return dict.fromkeys(NOMES)
    saida: dict[str, float | None] = {}
    for nome, dias in (("media_12_semanas", 84), ("media_4_semanas", 28)):
        a = max(inicio, pos - dias)
        m = _media_sem_evento(valores[a:pos], evento[a:pos])
        saida[nome] = None if m is None else m * fator
    saida["motor_alfred"] = taxa_motor
    saida["ano_anterior"] = None
    if pos - inicio >= 364 + 56:
        ano = pos - 364
        janela = valores[ano : ano + HORIZONTE_AVALIACAO_DIAS]
        a = _media_sem_evento(valores[pos - 56 : pos], evento[pos - 56 : pos])
        b = _media_sem_evento(valores[ano - 56 : ano], evento[ano - 56 : ano])
        if janela.size and a is not None and b:
            saida["ano_anterior"] = float(janela.sum() / HORIZONTE_AVALIACAO_DIAS * np.clip(a / b, 0.5, 2.0))
    return saida


def escolher_arrays(
    valores: np.ndarray,
    evento: np.ndarray,
    inicio: int,
    base: pd.Timestamp,
    fator_evento: Callable[[pd.Timestamp], float],
    taxa_motor: Callable[[int], float | None] | None = None,
    taxa_motor_hoje: float | None = None,
) -> Escolha | None:
    """Núcleo em numpy. `valores[i]` é a venda do dia `base + i`; o último
    elemento é ontem, então hoje é a posição `len(valores)`. `evento` é a
    máscara de dias de evento alinhada a `valores`."""
    n = len(valores)
    h = HORIZONTE_AVALIACAO_DIAS
    erros: dict[str, float | None] = dict.fromkeys(NOMES, 0.0)
    origens = 0
    for k in range(N_ORIGENS):
        pos = n - h - PASSO_ORIGENS_DIAS * k
        if pos - inicio < 28:
            break
        real = float(valores[pos : pos + h].sum())
        fator = fator_evento(base + pd.Timedelta(days=pos))
        motor = taxa_motor(pos) if taxa_motor is not None else None
        for nome, taxa in candidatos(valores, evento, inicio, pos, fator, motor).items():
            erros[nome] = None if (taxa is None or erros[nome] is None) else erros[nome] + abs(taxa * h - real)
        origens += 1
    if origens < MIN_ORIGENS:
        return None
    hoje_cand = candidatos(valores, evento, inicio, n, fator_evento(base + pd.Timedelta(days=n)), taxa_motor_hoje)
    validos = {m: e for m, e in erros.items() if e is not None and hoje_cand.get(m) is not None}
    if PADRAO not in validos:
        return None
    metodo = PADRAO
    melhor = min(validos, key=lambda m: (validos[m], m != PADRAO))
    if validos[melhor] <= MARGEM_TROCA * validos[PADRAO]:
        metodo = melhor
    return Escolha(
        metodo=metodo,
        taxa_diaria=max(float(hoje_cand[metodo]), 0.0),
        erros={m: (None if e is None else round(e, 2)) for m, e in erros.items()},
        origens=origens,
    )


def escolher(
    serie: pd.Series,
    hoje: pd.Timestamp,
    eventos: list,
    fator_evento: Callable[[pd.Timestamp], float],
    taxa_motor: Callable[[pd.Timestamp], float | None] | None = None,
    taxa_motor_hoje: float | None = None,
) -> Escolha | None:
    """Escolhe o método do SKU. `serie`: venda diária desde a primeira venda
    até ontem (dias sem venda = 0). Devolve None sem histórico para avaliar
    (menos de 2 datas passadas com 28 dias antes delas): aí a análise segue
    com o motor, como antes."""
    if serie.empty:
        return None
    hoje = pd.Timestamp(hoje).normalize()
    base = serie.index.min().normalize()
    indice = pd.date_range(base, hoje - pd.Timedelta(days=1), freq="D")
    valores = serie.reindex(indice, fill_value=0.0).to_numpy(dtype="float64")
    evento = forecast.mascara_dias_de_evento(indice, eventos)
    motor = None if taxa_motor is None else (lambda pos: taxa_motor(base + pd.Timedelta(days=pos)))
    return escolher_arrays(valores, evento, 0, base, fator_evento, motor, taxa_motor_hoje)
