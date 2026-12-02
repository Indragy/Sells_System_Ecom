"""Parâmetros financeiros por canal (comissões, impostos, prazos) e limites
da empresa (margem mínima, payback máximo, caixa mínimo...), editáveis na
interface. Os valores iniciais ficam em data/parametros_financeiros.json —
taxas começam vazias: o Alfred não inventa número, avisa a lacuna."""

from __future__ import annotations

import copy
import json
from pathlib import Path

import dados_empresa
from nucleo_financeiro import CustosVenda

ARQUIVO_PADRAO = Path(__file__).resolve().parents[1] / "data" / "parametros_financeiros.json"
CHAVE = "parametros_financeiros"

CAMPOS_CANAL = (
    "comissao_percentual",
    "taxa_fixa_pedido",
    "frete_subsidiado",
    "imposto_venda_percentual",
    "embalagem",
    "cac",
    "provisao_devolucao_percentual",
    "prazo_repasse_dias",
)
SECOES = {
    "limites": ("margem_minima_percentual", "payback_maximo_dias", "caixa_minimo", "cobertura_maxima_dias"),
    "caixa": ("caixa_atual", "despesas_fixas_semanais", "custo_capital_mensal_percentual"),
    "pesos_score": ("margem", "roi", "giro", "payback", "caixa"),
    "cenarios": ("conservador", "base", "otimista"),
}
# Campos que podem ser negativos: caixa atual (conta no vermelho).
_PODE_NEGATIVO = {"caixa_atual"}
_PERCENTUAIS = {
    "comissao_percentual",
    "imposto_venda_percentual",
    "provisao_devolucao_percentual",
    "custo_capital_mensal_percentual",
}
MAX_CANAIS = 20


class ParametrosInvalidos(ValueError):
    pass


def padrao() -> dict:
    bruto = json.loads(ARQUIVO_PADRAO.read_text(encoding="utf-8"))
    bruto.pop("_leia_me", None)
    return bruto


def _numero(nome: str, valor, campo: str | None = None) -> float | None:
    campo = campo or nome
    if valor is None or valor == "":
        return None
    if isinstance(valor, bool):
        raise ParametrosInvalidos(f"'{nome}' precisa ser um número.")
    try:
        numero = float(valor)
    except (TypeError, ValueError) as exc:
        raise ParametrosInvalidos(f"'{nome}' precisa ser um número (recebido: {valor!r}).") from exc
    if numero != numero or numero in (float("inf"), float("-inf")):
        raise ParametrosInvalidos(f"'{nome}' precisa ser um número finito.")
    if numero < 0 and campo not in _PODE_NEGATIVO:
        raise ParametrosInvalidos(f"'{nome}' não pode ser negativo.")
    if campo in _PERCENTUAIS and numero > 100:
        raise ParametrosInvalidos(f"'{nome}' é um percentual: use um valor entre 0 e 100.")
    return numero


def validar(parametros: dict) -> dict:
    """Devolve uma cópia limpa: só campos conhecidos, números validados.
    Levanta ParametrosInvalidos com mensagem para o usuário."""
    if not isinstance(parametros, dict):
        raise ParametrosInvalidos("Parâmetros precisam ser um objeto.")
    canais = parametros.get("canais") or {}
    if not isinstance(canais, dict) or len(canais) > MAX_CANAIS:
        raise ParametrosInvalidos(f"'canais' precisa ser uma lista de até {MAX_CANAIS} canais.")
    limpo: dict = {"canais": {}}
    for nome, valores in canais.items():
        nome = str(nome).strip()
        if not nome or len(nome) > 60:
            raise ParametrosInvalidos("Nome de canal vazio ou longo demais (máx. 60 caracteres).")
        valores = valores if isinstance(valores, dict) else {}
        limpo["canais"][nome] = {campo: _numero(f"{nome}.{campo}", valores.get(campo), campo) for campo in CAMPOS_CANAL}
    for secao, campos in SECOES.items():
        valores = parametros.get(secao) or {}
        limpo[secao] = {campo: _numero(campo, valores.get(campo)) for campo in campos}
    return limpo


def carregar(tenant_id: str) -> dict:
    """Parâmetros da empresa; o que ela nunca salvou vem do padrão."""
    base = padrao()
    salvo = dados_empresa.ler(tenant_id, CHAVE)
    if isinstance(salvo, dict):
        if salvo.get("canais"):
            base["canais"] = copy.deepcopy(salvo["canais"])
        for secao in SECOES:
            base[secao] = {**base.get(secao, {}), **(salvo.get(secao) or {})}
    return validar(base)


def salvar(tenant_id: str, parametros: dict) -> dict:
    limpo = validar(parametros)
    dados_empresa.gravar(tenant_id, CHAVE, limpo)
    return limpo


def custos_do_canal(parametros: dict, canal: str) -> tuple[CustosVenda, list[str]]:
    """Custos de venda do canal + lista de lacunas (campos não configurados,
    tratados como zero na conta e sempre avisados ao usuário)."""
    valores = (parametros.get("canais") or {}).get(canal)
    if valores is None:
        return CustosVenda(), [f"canal '{canal}' não configurado nos parâmetros (taxas tratadas como zero)"]
    lacunas = [f"{canal}: {campo} não configurado" for campo in CAMPOS_CANAL if valores.get(campo) is None]
    campos = {c: float(valores.get(c) or 0) for c in CAMPOS_CANAL if c != "prazo_repasse_dias"}
    return CustosVenda(**campos), lacunas


def prazo_repasse(parametros: dict, canal: str) -> tuple[int, list[str]]:
    valor = ((parametros.get("canais") or {}).get(canal) or {}).get("prazo_repasse_dias")
    if valor is None:
        return 0, [f"{canal}: prazo_repasse_dias não configurado (considerado 0 dia)"]
    return int(valor), []
