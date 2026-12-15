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
from collections import OrderedDict
from contextvars import ContextVar
from dataclasses import dataclass, field
from datetime import date, datetime

import numpy as np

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
    contradicoes: list[str] = field(default_factory=list)

    def resumo(self) -> str:
        partes = [*self.numeros_invalidos, *self.skus_invalidos, *self.contradicoes]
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
        self.codigos: set[str] = set()

    def copia(self) -> _Permitidos:
        nova = _Permitidos()
        nova.numeros, nova.datas, nova.codigos = set(self.numeros), set(self.datas), set(self.codigos)
        return nova

    def adicionar_numero(self, valor: float) -> None:
        if valor != valor or valor in (float("inf"), float("-inf")):  # NaN/inf
            return
        self.numeros.add(float(valor))
        self.numeros.add(abs(float(valor)))
        if abs(valor) <= 1:
            self.numeros.add(abs(float(valor)) * 100)  # fração mostrada como %

    def adicionar_texto(self, texto: str) -> None:
        datas, numeros, codigos = _extrair_do_texto(texto)
        self.datas |= datas
        self.numeros |= numeros
        self.codigos |= codigos

    def percorrer(self, valor) -> None:
        """Junta números, textos, datas e códigos de `valor` (qualquer
        profundidade). Iterativo e em lote (item 11): a análise de 1.000 SKUs
        tem ~4 milhões de nós; a regra de cada tipo é a mesma de antes."""
        numeros: list[float] = []
        textos: set[str] = set()
        pilha = [valor]
        while pilha:
            v = pilha.pop()
            if isinstance(v, bool) or v is None:
                continue
            if isinstance(v, (int, float)):
                numeros.append(float(v))
            elif isinstance(v, str):
                textos.add(v)
            elif isinstance(v, (datetime, date)):
                self.datas.add(v if isinstance(v, date) and not isinstance(v, datetime) else v.date())
            elif isinstance(v, dict):
                for chave, x in v.items():
                    if isinstance(chave, str):
                        textos.add(chave)
                    pilha.append(x)
            elif isinstance(v, (list, tuple)):
                numeros.append(float(len(v)))
                pilha.extend(v)
        for texto in textos:
            datas, nums, codigos = _extrair_do_texto(texto)
            self.datas |= datas
            self.numeros |= nums
            self.codigos |= codigos
        if numeros:
            arr = np.asarray(numeros, dtype="float64")
            arr = arr[np.isfinite(arr)]  # NaN/inf ficam de fora, como em adicionar_numero
            absolutos = np.abs(arr)
            self.numeros.update(arr.tolist())
            self.numeros.update(absolutos.tolist())
            self.numeros.update((absolutos[absolutos <= 1] * 100).tolist())  # fração mostrada como %


# Item 11: a análise de uma loja de 1.000 SKUs tem ~1,5 milhão de textos, quase
# todos repetidos (nomes de campo, canais, status). O que cada texto rende
# (datas, números, códigos) fica guardado aqui, pelo próprio texto: nunca
# fica desatualizado. Mesma extração de antes, linha por linha.
_CACHE_TEXTOS: dict[str, tuple[frozenset, frozenset, frozenset]] = {}
_MAX_CACHE_TEXTOS = 200_000


def _extrair_do_texto(texto: str) -> tuple[frozenset, frozenset, frozenset]:
    em_cache = _CACHE_TEXTOS.get(texto)
    if em_cache is not None:
        return em_cache
    p = _Permitidos()
    p.datas |= _datas_em(texto)
    for m in _PADRAO_DATA.finditer(texto):
        dia, mes, ano = m.groups()
        for d in _montar_datas(dia, mes, ano):
            p.datas.add(d)
    sem_datas = _PADRAO_DATA.sub(" ", _PADRAO_ISO.sub(" ", texto))
    for m in _PADRAO_NUMERO.finditer(sem_datas):
        for v in _interpretacoes(m.group(1)):
            p.adicionar_numero(v)
    for c in _PADRAO_CODIGO.findall(texto):
        p.codigos.add(c.upper())
    resultado = (frozenset(p.datas), frozenset(p.numeros), frozenset(p.codigos))
    if len(_CACHE_TEXTOS) >= _MAX_CACHE_TEXTOS:
        _CACHE_TEXTOS.clear()
    _CACHE_TEXTOS[texto] = resultado
    return resultado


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


_UNIDADES = {
    "zero": 0,
    "um": 1,
    "uma": 1,
    "dois": 2,
    "duas": 2,
    "tres": 3,
    "quatro": 4,
    "cinco": 5,
    "seis": 6,
    "sete": 7,
    "oito": 8,
    "nove": 9,
    "dez": 10,
    "onze": 11,
    "doze": 12,
    "treze": 13,
    "catorze": 14,
    "quatorze": 14,
    "quinze": 15,
    "dezesseis": 16,
    "dezessete": 17,
    "dezoito": 18,
    "dezenove": 19,
    "vinte": 20,
    "trinta": 30,
    "quarenta": 40,
    "cinquenta": 50,
    "sessenta": 60,
    "setenta": 70,
    "oitenta": 80,
    "noventa": 90,
    "cem": 100,
    "cento": 100,
    "duzentos": 200,
    "duzentas": 200,
    "trezentos": 300,
    "trezentas": 300,
    "quatrocentos": 400,
    "quatrocentas": 400,
    "quinhentos": 500,
    "quinhentas": 500,
    "seiscentos": 600,
    "seiscentas": 600,
    "setecentos": 700,
    "setecentas": 700,
    "oitocentos": 800,
    "oitocentas": 800,
    "novecentos": 900,
    "novecentas": 900,
}
_PALAVRAS_NUMERO = "|".join(sorted(_UNIDADES, key=len, reverse=True))
_PADRAO_EXTENSO = re.compile(
    rf"\b(?:{_PALAVRAS_NUMERO}|mil)(?:\s+(?:e\s+)?(?:{_PALAVRAS_NUMERO}|mil))*\b", re.IGNORECASE
)


def _sem_acento(texto: str) -> str:
    import unicodedata

    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def numero_por_extenso(texto: str) -> int | None:
    """'cento e cinquenta e uma' -> 151; 'dois mil e trezentos' -> 2300."""
    total, parcial, achou = 0, 0, False
    for palavra in _sem_acento(texto.lower()).split():
        if palavra == "e":
            continue
        if palavra == "mil":
            total += (parcial or 1) * 1000
            parcial, achou = 0, True
        elif palavra in _UNIDADES:
            parcial += _UNIDADES[palavra]
            achou = True
        else:
            return None
    return total + parcial if achou else None


# Recomendação contrária ao plano (auditoria independente de 10/11/2026).
_NEGA_COMPRA = re.compile(
    r"\b(n[aã]o\s+(compre|comprar|precisa|é\s+preciso|e\s+preciso|h[aá]\s+necessidade)|nenhuma\s+compra|"
    r"dispens[ae]|sem\s+necessidade\s+de\s+compra|evite\s+comprar|adie)",
    re.IGNORECASE,
)
_PEDE_COMPRA = re.compile(
    r"\b(compre|comprar|reponha|repor|fa[cç]a\s+(o\s+)?pedido|encomende|pe[cç]a\s+\d|priorize\s+a\s+compra)",
    re.IGNORECASE,
)


# Item 11: numa conversa, a mesma análise (já conferida pela assinatura) volta
# a cada mensagem e percorrê-la duas vezes custava ~0,3 s de CPU. A rota do
# chat associa o objeto do payload à impressão digital dos bytes assinados
# (`associar_chave`); o percurso só é reaproveitado quando `validar_texto`
# recebe ESSE MESMO objeto (`is`). Qualquer outro payload é percorrido inteiro.
_CHAVE_PAYLOAD: ContextVar[tuple[object, str] | None] = ContextVar("chave_payload_validador", default=None)
_CACHE_BASES: OrderedDict[str, tuple[_Permitidos, _Permitidos]] = OrderedDict()
_MAX_CACHE_BASES = 8


def associar_chave(payload: dict | None, chave: str | None) -> None:
    """Marca `payload` (este objeto) como o conteúdo dos bytes de impressão
    `chave`, para o resto deste pedido."""
    _CHAVE_PAYLOAD.set((payload, chave) if payload is not None and chave else None)


def _bases(payload: dict) -> tuple[_Permitidos, _Permitidos]:
    """Permitidos gerais (sem os SKUs, com as contagens) e de tudo, antes
    das fontes extras. Cópias: quem chama pode alterar."""
    marcado = _CHAVE_PAYLOAD.get()
    chave = marcado[1] if marcado is not None and marcado[0] is payload else None
    if chave is not None and chave in _CACHE_BASES:
        _CACHE_BASES.move_to_end(chave)
        geral, tudo = _CACHE_BASES[chave]
        return geral.copia(), tudo.copia()
    geral = _Permitidos()
    geral.percorrer({k: v for k, v in payload.items() if k != "skus"})
    _contagens_do_payload(payload, geral)
    tudo = _Permitidos()
    tudo.percorrer(payload)
    if chave is not None:
        _CACHE_BASES[chave] = (geral.copia(), tudo.copia())
        while len(_CACHE_BASES) > _MAX_CACHE_BASES:
            _CACHE_BASES.popitem(last=False)
    return geral, tudo


def _frases(texto: str) -> list[str]:
    return [f for f in re.split(r"(?<=[.!?;])\s+|\n+", texto) if f.strip()]


def validar_texto(texto: str, payload: dict | None, extras: list[str] | None = None) -> ResultadoValidacao:
    """Confere números, datas e códigos de SKU de `texto`, FRASE A FRASE.

    Numa frase que cita um SKU, cada número precisa estar nos dados DESSE
    SKU ou nos números gerais do pacote (totais, horizonte, contagens) —
    não basta existir em outro SKU. Números por extenso também são
    conferidos, e recomendação contrária ao plano ("não compre" o que o
    plano manda comprar, ou "compre" o que não precisa) é recusada.
    `extras`: textos confiáveis que a IA pode repetir (mensagem do usuário,
    resultado de ferramenta Python)."""
    payload = payload or {}
    skus = [x for x in payload.get("skus", []) if isinstance(x, dict)]
    por_sku = {str(x.get("sku")).upper(): x for x in skus}

    geral, tudo = _bases(payload)
    for extra in extras or []:
        geral.adicionar_texto(str(extra))
    for fonte in (geral, tudo):
        for d in list(fonte.datas) + list(tudo.datas):
            fonte.adicionar_numero(float(d.year))
    tudo.numeros |= geral.numeros
    tudo.datas |= geral.datas
    tudo.codigos |= geral.codigos

    cache_sku: dict[str, _Permitidos] = {}

    def _do_sku(codigo: str) -> _Permitidos:
        if codigo not in cache_sku:
            p = _Permitidos()
            p.percorrer(por_sku[codigo])
            cache_sku[codigo] = p
        return cache_sku[codigo]

    numeros_invalidos: list[str] = []
    skus_invalidos: list[str] = []
    contradicoes: list[str] = []

    for frase in _frases(texto):
        restante = frase
        citados: list[str] = []
        for codigo in sorted(set(_PADRAO_CODIGO.findall(frase)), key=len, reverse=True):
            maiusculo = codigo.upper()
            if maiusculo in por_sku:
                citados.append(maiusculo)
            elif maiusculo in tudo.codigos or maiusculo in _SIGLAS_PERMITIDAS:
                pass
            elif re.fullmatch(r"\d+(?:[.,]\d+)?(?:x|un|d|h|%)", codigo, flags=re.IGNORECASE):
                continue  # "90un", "5x", "12d": é número com unidade, validado abaixo
            else:
                skus_invalidos.append(codigo)
            restante = re.sub(rf"(?<![\w-]){re.escape(codigo)}(?![\w])", " ", restante)
        for conhecido in sorted(por_sku, key=len, reverse=True):
            if re.search(re.escape(conhecido), restante, flags=re.IGNORECASE):
                citados.append(conhecido)
                restante = re.sub(re.escape(conhecido), " ", restante, flags=re.IGNORECASE)
        citados = sorted(set(citados))

        # Permitidos desta frase: com SKU citado, só os dados dele + gerais.
        if citados:
            numeros = set(geral.numeros)
            datas = set(geral.datas)
            for c in citados:
                numeros |= _do_sku(c).numeros
                datas |= _do_sku(c).datas
        else:
            numeros, datas = tudo.numeros, tudo.datas
        ordenados = sorted(numeros)

        for m in _PADRAO_ISO.finditer(restante):
            if not (_datas_em(m.group(0)) & datas):
                numeros_invalidos.append(m.group(0))
        restante = _PADRAO_ISO.sub(" ", restante)
        for m in _PADRAO_DATA.finditer(restante):
            dia, mes, ano = m.groups()
            if ano is None:
                if not any((d.day, d.month) == (int(dia), int(mes)) for d in datas):
                    numeros_invalidos.append(m.group(0))
                continue
            if not any(d in datas for d in _montar_datas(dia, mes, ano)):
                numeros_invalidos.append(m.group(0))
        restante = _PADRAO_DATA.sub(" ", restante)

        for m in _PADRAO_NUMERO.finditer(restante):
            bruto, multiplicador = m.group(1), (m.group(2) or "").strip().lower()
            fator = 1_000.0 if multiplicador == "mil" else (1_000_000.0 if multiplicador.startswith("milh") else 1.0)
            tolerancia = 0.05 if fator > 1 else 0.005
            if not any(_proximo(v * fator, ordenados, tolerancia) for v in _interpretacoes(bruto)):
                numeros_invalidos.append(bruto)

        for m in _PADRAO_EXTENSO.finditer(_sem_acento(_PADRAO_NUMERO.sub(" ", restante))):
            valor = numero_por_extenso(m.group(0))
            if valor is not None and valor > 3 and not _proximo(float(valor), ordenados, 0.005):
                numeros_invalidos.append(m.group(0))

        if len(citados) == 1:
            sugerido = por_sku[citados[0]].get("quantidade_sugerida")
            if sugerido is not None:
                nega = bool(_NEGA_COMPRA.search(frase))
                if sugerido > 0 and nega:
                    contradicoes.append(f"{citados[0]}: o plano manda comprar, o texto diz para não comprar")
                elif sugerido == 0 and not nega and _PEDE_COMPRA.search(frase):
                    contradicoes.append(f"{citados[0]}: o plano não sugere compra, o texto pede compra")

    return ResultadoValidacao(
        ok=not numeros_invalidos and not skus_invalidos and not contradicoes,
        numeros_invalidos=numeros_invalidos,
        skus_invalidos=skus_invalidos,
        contradicoes=contradicoes,
    )
