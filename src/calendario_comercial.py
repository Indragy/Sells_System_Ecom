"""
Calendário comercial configurável (Black Friday, Natal, Dia das Mães, dias
duplos etc.) usado por `forecast.py`.

As datas NÃO são fixas no código: vêm de `config/calendario_comercial.json`
(editável pelo cliente) ou de outro arquivo apontado pela variável de
ambiente `ALFRED_CALENDARIO_COMERCIAL`. Este módulo só lê, valida e expande
as regras em datas concretas — o efeito de cada data na demanda é medido do
histórico em `forecast.py`, nunca suposto aqui.
"""
from __future__ import annotations

import calendar
import json
import os
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

CAMINHO_PADRAO = Path(__file__).resolve().parent.parent / "config" / "calendario_comercial.json"

DIAS_DA_SEMANA = {
    "segunda": 0,
    "terca": 1,
    "terça": 1,
    "quarta": 2,
    "quinta": 3,
    "sexta": 4,
    "sabado": 5,
    "sábado": 5,
    "domingo": 6,
}


class CalendarioInvalido(ValueError):
    """Arquivo de calendário com formato inválido (mensagem diz qual data e por quê)."""


@dataclass(frozen=True)
class DataComercial:
    nome: str
    regra: dict
    dias_antes: int = 0
    dias_depois: int = 0
    fator_manual: float | None = None

    def ocorrencias(self, ano: int) -> list[pd.Timestamp]:
        """Data(s) central(is) desta data comercial no ano (pode ser vazio,
        ex.: regra "datas" sem nenhuma data naquele ano)."""
        tipo = self.regra["tipo"]
        if tipo == "fixa":
            mes, dia = self.regra["mes"], self.regra["dia"]
            if dia > calendar.monthrange(ano, mes)[1]:
                return []  # 29/02 em ano não bissexto
            return [pd.Timestamp(year=ano, month=mes, day=dia)]
        if tipo == "dia_da_semana_do_mes":
            mes = self.regra["mes"]
            alvo = DIAS_DA_SEMANA[self.regra["dia_semana"].strip().lower()]
            ordem = self.regra["ordem"]
            dias = [
                pd.Timestamp(year=ano, month=mes, day=d)
                for d in range(1, calendar.monthrange(ano, mes)[1] + 1)
                if calendar.weekday(ano, mes, d) == alvo
            ]
            data = dias[ordem - 1] if ordem > 0 else dias[ordem]
            return [data + pd.Timedelta(days=int(self.regra.get("deslocamento_dias", 0)))]
        # tipo == "datas"
        return [pd.Timestamp(d) for d in self.regra["datas"] if pd.Timestamp(d).year == ano]

    def janelas(self, inicio: pd.Timestamp, fim: pd.Timestamp) -> list[tuple[pd.Timestamp, pd.Timestamp, pd.Timestamp]]:
        """(data_central, início_janela, fim_janela) de cada ocorrência cuja
        janela toca [inicio, fim]."""
        resultado = []
        for ano in range(inicio.year - 1, fim.year + 2):
            for data in self.ocorrencias(ano):
                ini = data - pd.Timedelta(days=self.dias_antes)
                fi = data + pd.Timedelta(days=self.dias_depois)
                if fi >= inicio and ini <= fim:
                    resultado.append((data, ini, fi))
        return resultado


def _validar_regra(nome: str, regra: dict) -> None:
    if not isinstance(regra, dict) or "tipo" not in regra:
        raise CalendarioInvalido(f"'{nome}': 'regra' precisa ser um objeto com 'tipo'.")
    tipo = regra["tipo"]
    if tipo == "fixa":
        mes, dia = regra.get("mes"), regra.get("dia")
        if not (isinstance(mes, int) and 1 <= mes <= 12 and isinstance(dia, int) and 1 <= dia <= 31):
            raise CalendarioInvalido(f"'{nome}': regra fixa precisa de 'mes' (1-12) e 'dia' (1-31).")
        if dia > calendar.monthrange(2024, mes)[1]:  # 2024 é bissexto: aceita 29/02
            raise CalendarioInvalido(f"'{nome}': o mês {mes} não tem dia {dia}.")
    elif tipo == "dia_da_semana_do_mes":
        mes, ordem = regra.get("mes"), regra.get("ordem")
        dia_semana = str(regra.get("dia_semana", "")).strip().lower()
        if not (isinstance(mes, int) and 1 <= mes <= 12):
            raise CalendarioInvalido(f"'{nome}': 'mes' precisa ser de 1 a 12.")
        if dia_semana not in DIAS_DA_SEMANA:
            raise CalendarioInvalido(f"'{nome}': 'dia_semana' inválido ({regra.get('dia_semana')!r}).")
        if not (isinstance(ordem, int) and ordem in (1, 2, 3, 4, -1)):
            raise CalendarioInvalido(f"'{nome}': 'ordem' precisa ser 1, 2, 3, 4 ou -1 (último).")
        if not isinstance(regra.get("deslocamento_dias", 0), int):
            raise CalendarioInvalido(f"'{nome}': 'deslocamento_dias' precisa ser inteiro.")
    elif tipo == "datas":
        datas = regra.get("datas")
        if not isinstance(datas, list) or not datas:
            raise CalendarioInvalido(f"'{nome}': regra 'datas' precisa de uma lista não vazia em 'datas'.")
        for d in datas:
            try:
                pd.Timestamp(d)
            except (ValueError, TypeError) as exc:
                raise CalendarioInvalido(f"'{nome}': data inválida {d!r}.") from exc
    else:
        raise CalendarioInvalido(f"'{nome}': tipo de regra desconhecido {tipo!r}.")


def interpretar_calendario(conteudo: dict) -> list[DataComercial]:
    """Valida o conteúdo (já como dict) e devolve as datas ATIVAS."""
    if not isinstance(conteudo, dict) or not isinstance(conteudo.get("datas"), list):
        raise CalendarioInvalido("o arquivo precisa ter uma lista 'datas'.")
    datas: list[DataComercial] = []
    nomes: set[str] = set()
    for i, item in enumerate(conteudo["datas"], start=1):
        if not isinstance(item, dict) or not str(item.get("nome", "")).strip():
            raise CalendarioInvalido(f"item {i}: cada data precisa de um 'nome'.")
        nome = str(item["nome"]).strip()
        if nome in nomes:
            raise CalendarioInvalido(f"'{nome}' aparece mais de uma vez.")
        nomes.add(nome)
        if item.get("ativo", True) is False:
            continue
        _validar_regra(nome, item.get("regra"))
        antes, depois = item.get("dias_antes", 0), item.get("dias_depois", 0)
        if not (isinstance(antes, int) and isinstance(depois, int) and 0 <= antes <= 60 and 0 <= depois <= 60):
            raise CalendarioInvalido(f"'{nome}': 'dias_antes'/'dias_depois' precisam ser inteiros de 0 a 60.")
        fator = item.get("fator_manual")
        if fator is not None and not (isinstance(fator, (int, float)) and 0.1 <= fator <= 10):
            raise CalendarioInvalido(f"'{nome}': 'fator_manual' precisa ser null ou um número entre 0,1 e 10.")
        datas.append(
            DataComercial(
                nome=nome,
                regra=item["regra"],
                dias_antes=antes,
                dias_depois=depois,
                fator_manual=float(fator) if fator is not None else None,
            )
        )
    return datas


def carregar_calendario(caminho: str | Path | None = None) -> list[DataComercial]:
    """Lê o calendário de `caminho`, ou de `ALFRED_CALENDARIO_COMERCIAL`, ou
    do arquivo padrão do repositório."""
    caminho = Path(caminho or os.environ.get("ALFRED_CALENDARIO_COMERCIAL") or CAMINHO_PADRAO)
    try:
        conteudo = json.loads(caminho.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise CalendarioInvalido(f"{caminho.name}: JSON inválido ({exc}).") from exc
    return interpretar_calendario(conteudo)
