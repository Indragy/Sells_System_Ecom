"""Conferência do texto livre da IA contra os dados calculados.

Regra do produto: as contas são 100% Python; a IA só prioriza, alerta e
redige. Este módulo garante a segunda metade da regra — nenhum NÚMERO, DATA
ou código de SKU escrito pela IA chega ao usuário sem existir nos dados que
o Python calculou (o `payload`), na mensagem do usuário ou no resultado de
uma ferramenta Python. Se algo não bater, quem chama mostra só a versão
determinística.

O que a checagem NÃO pega (limite honesto): um número que existe nos dados,
mas citado no lugar errado (ex.: a quantidade de um SKU atribuída a outro).
Para isso os documentos com as tabelas são sempre montados em Python, nunca
pela IA.
"""

from __future__ import annotations

import bisect
import re
from dataclasses import dataclass, field
from datetime import date, datetime

# Siglas comuns em texto de e-commerce que parecem código mas não são SKU.
_SIGLAS_PERMITIDAS = {"B2B", "B2C", "4K", "5G", "3D", "24H", "48H", "72H", "ICMS-ST", "P95"}

_PADRAO_DATA = re.compile(r"(?<![\d/])(\d{1,2})/(\d{1,2})(?:/(\d{2,4}))?(?![\d/])")
_PADRAO_ISO = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
# Número em formato brasileiro ou simples: 1.234,56 | 1234,5 | 12.5 | 90
_PADRAO_NUMERO = re.compile(
    r"(?<![\w.,])(-?\d{1,3}(?:\.\d{3})+(?:,\d+)?|-?\d+(?:,\d+)?(?:\.\d+)?)(\s*(?:mil|milh[õo]es|milh[ãa]o)\b)?",
    re.IGNORECASE,
)
_PADRAO_CODIGO = re.compile(r"(?<![\w-])([A-Za-z]{1,10}[-_]?\d[\w-]*|\d+[A-Za-z][\w-]*)(?![\w])")


@dataclass
class ResultadoValidacao:
    ok: bool
    numeros_invalidos: list[str] = field(default_factory=list)
    skus_invalidos: list[str] = field(default_factory=list)

    def resumo(self) -> str:
        partes = [*self.numeros_invalidos, *self.skus_invalidos]
        return ", ".join(partes[:5]) + (" …" if len(partes) > 5 else "")


def _interpretacoes(texto: str) -> list[float]:
    """Um mesmo texto pode ser lido de mais de um jeito ("1.234" = mil
    duzentos e trinta e quatro, "12.5" = doze e meio). Devolve todas."""
    t = texto.strip()
    candidatos: list[float] = []
    if "," in t:
        try:
            candidatos.append(float(t.replace(".", "").replace(",", ".")))
        except ValueError:
            pass
    else:
        try:
            candidatos.append(float(t))
        except ValueError:
            pass
        if re.fullmatch(r"-?\d{1,3}(?:\.\d{3})+", t):
            candidatos.append(float(t.replace(".", "")))
    return candidatos


def _datas_em(texto: str) -> set[date]:
    datas = set()
    for a, m, d in _PADRAO_ISO.findall(texto):
        try:
            datas.add(date(int(a), int(m), int(d)))
        except ValueError:
            pass
    return datas


class _Permitidos:
    def __init__(self) -> None:
        self.numeros: set[float] = set()
        self.datas: set[date] = set()
        self.textos: list[str] = []
        self.codigos: set[str] = set()

    def adicionar_numero(self, valor: float) -> None:
        if valor != valor or valor in (float("inf"), float("-inf")):  # NaN/inf
            return
        self.numeros.add(float(valor))
        self.numeros.add(abs(float(valor)))
        if abs(valor) <= 1:
            self.numeros.add(abs(float(valor)) * 100)  # fração mostrada como %

    def adicionar_texto(self, texto: str) -> None:
        self.textos.append(texto)
        self.datas |= _datas_em(texto)
        for m in _PADRAO_DATA.finditer(texto):
            dia, mes, ano = m.groups()
            for d in _montar_datas(dia, mes, ano):
                self.datas.add(d)
        sem_datas = _PADRAO_DATA.sub(" ", _PADRAO_ISO.sub(" ", texto))
        for m in _PADRAO_NUMERO.finditer(sem_datas):
            for v in _interpretacoes(m.group(1)):
                self.adicionar_numero(v)
        for c in _PADRAO_CODIGO.findall(texto):
            self.codigos.add(c.upper())

    def percorrer(self, valor) -> None:
        if isinstance(valor, bool) or valor is None:
            return
        if isinstance(valor, (int, float)):
            self.adicionar_numero(float(valor))
        elif isinstance(valor, str):
            self.adicionar_texto(valor)
        elif isinstance(valor, (datetime, date)):
            self.datas.add(valor if isinstance(valor, date) and not isinstance(valor, datetime) else valor.date())
        elif isinstance(valor, dict):
            for chave, v in valor.items():
                if isinstance(chave, str):
                    self.adicionar_texto(chave)
                self.percorrer(v)
        elif isinstance(valor, (list, tuple)):
            self.adicionar_numero(float(len(valor)))
            for v in valor:
                self.percorrer(v)


def _montar_datas(dia: str, mes: str, ano: str | None) -> list[date]:
    try:
        if ano is None:
            return []
        a = int(ano) + (2000 if len(ano) == 2 else 0)
        return [date(a, int(mes), int(dia))]
    except ValueError:
        return []


def _contagens_do_payload(payload: dict, permitidos: _Permitidos) -> None:
    """Contagens que a IA costuma citar ("3 SKUs críticos") e que não estão
    escritas como um campo do payload: calculadas aqui, em Python."""
    skus = payload.get("skus") or []
    for chave in ("urgencia", "classe_abc", "curva_abc", "saude", "fornecedor_recomendado"):
        contagem: dict = {}
        for s in skus:
            if isinstance(s, dict) and chave in s:
                contagem[s[chave]] = contagem.get(s[chave], 0) + 1
        for n in contagem.values():
            permitidos.adicionar_numero(float(n))
    permitidos.adicionar_numero(
        float(sum(1 for s in skus if isinstance(s, dict) and (s.get("quantidade_sugerida") or 0) > 0))
    )
    for n in (0, 1, 2, 3):  # "um", "dois", "três documentos" — sem peso de decisão
        permitidos.adicionar_numero(float(n))


def _proximo(valor: float, ordenados: list[float], tolerancia_relativa: float) -> bool:
    tolerancia = max(0.051, abs(valor) * tolerancia_relativa)
    i = bisect.bisect_left(ordenados, valor - tolerancia)
    return i < len(ordenados) and ordenados[i] <= valor + tolerancia


def validar_texto(texto: str, payload: dict | None, extras: list[str] | None = None) -> ResultadoValidacao:
    """Confere números, datas e códigos de SKU de `texto`. `extras` são
    textos de fonte confiável que a IA pode repetir (mensagem do usuário,
    resultado de ferramenta Python)."""
    permitidos = _Permitidos()
    if payload:
        permitidos.percorrer(payload)
        _contagens_do_payload(payload, permitidos)
    for extra in extras or []:
        permitidos.adicionar_texto(str(extra))
    for d in permitidos.datas:  # "novembro de 2026", "Natal 2026"
        permitidos.adicionar_numero(float(d.year))
    ordenados = sorted(permitidos.numeros)
    skus_conhecidos = {str(s.get("sku")).upper() for s in (payload or {}).get("skus", []) if isinstance(s, dict)}

    numeros_invalidos: list[str] = []
    skus_invalidos: list[str] = []

    # 1) códigos de SKU citados (e retirados do texto antes de olhar números,
    #    para "FONE-01" não virar o número 1).
    restante = texto
    for codigo in sorted(set(_PADRAO_CODIGO.findall(texto)), key=len, reverse=True):
        maiusculo = codigo.upper()
        if maiusculo in skus_conhecidos or maiusculo in permitidos.codigos or maiusculo in _SIGLAS_PERMITIDAS:
            pass
        elif re.fullmatch(r"\d+(?:[.,]\d+)?(?:x|un|d|h|%)", codigo, flags=re.IGNORECASE):
            continue  # "90un", "5x", "12d": é número com unidade, validado abaixo
        else:
            skus_invalidos.append(codigo)
        restante = re.sub(rf"(?<![\w-]){re.escape(codigo)}(?![\w])", " ", restante)
    for conhecido in sorted(skus_conhecidos, key=len, reverse=True):
        restante = re.sub(re.escape(conhecido), " ", restante, flags=re.IGNORECASE)

    # 2) datas aaaa-mm-dd e dd/mm/aaaa
    for m in _PADRAO_ISO.finditer(restante):
        if not (_datas_em(m.group(0)) & permitidos.datas):
            numeros_invalidos.append(m.group(0))
    restante = _PADRAO_ISO.sub(" ", restante)
    for m in _PADRAO_DATA.finditer(restante):
        dia, mes, ano = m.groups()
        if ano is None:
            if not any((d.day, d.month) == (int(dia), int(mes)) for d in permitidos.datas):
                numeros_invalidos.append(m.group(0))
            continue
        if not any(d in permitidos.datas for d in _montar_datas(dia, mes, ano)):
            numeros_invalidos.append(m.group(0))
    restante = _PADRAO_DATA.sub(" ", restante)

    # 3) números
    for m in _PADRAO_NUMERO.finditer(restante):
        bruto, multiplicador = m.group(1), (m.group(2) or "").strip().lower()
        fator = 1_000.0 if multiplicador == "mil" else (1_000_000.0 if multiplicador.startswith("milh") else 1.0)
        tolerancia = 0.05 if fator > 1 else 0.005
        if not any(_proximo(v * fator, ordenados, tolerancia) for v in _interpretacoes(bruto)):
            numeros_invalidos.append(bruto)

    return ResultadoValidacao(
        ok=not numeros_invalidos and not skus_invalidos,
        numeros_invalidos=numeros_invalidos,
        skus_invalidos=skus_invalidos,
    )
