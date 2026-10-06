"""Consulta a tabela de taxas de marketplace extraída da planilha
(`alfred/reference_data/canais_e_taxas.json`) e aplica a faixa de preço
certa — nenhuma taxa é "lembrada" pela IA, vem sempre deste arquivo.
"""

from __future__ import annotations

import json
from decimal import Decimal
from functools import lru_cache
from pathlib import Path
from typing import TypedDict

from pydantic import BaseModel

_CAMINHO_PADRAO = Path(__file__).resolve().parent.parent / "reference_data" / "canais_e_taxas.json"


class _Faixa(TypedDict):
    id: int
    canal: str
    preco_de: float
    preco_ate: float | None
    comissao_percentual: float
    taxa_fixa_reais: float
    vendedor_paga_frete_gratis: bool
    observacao: str | None


class TaxaAplicada(BaseModel):
    canal: str
    comissao_percentual: Decimal
    taxa_fixa_reais: Decimal
    vendedor_paga_frete_gratis: bool

    def calcular_valor_liquido(self, preco_venda_reais: Decimal) -> Decimal:
        """Preço de venda menos comissão (% do preço) e taxa fixa — o
        quanto realmente entra no caixa por unidade vendida nesse canal."""
        comissao = preco_venda_reais * self.comissao_percentual
        return preco_venda_reais - comissao - self.taxa_fixa_reais


@lru_cache(maxsize=1)
def _carregar_faixas(caminho: Path = _CAMINHO_PADRAO) -> list[_Faixa]:
    with caminho.open(encoding="utf-8") as arquivo:
        dados = json.load(arquivo)
    faixas: list[_Faixa] = dados["faixas"]
    return faixas


def calcular_taxa_canal(canal: str, preco_venda_reais: Decimal) -> TaxaAplicada:
    """Encontra a faixa de preço certa para `canal` e `preco_venda_reais`
    em `canais_e_taxas.json`. Levanta `ValueError` quando o canal não
    existe ou nenhuma faixa cobre o preço informado — nunca inventa uma
    taxa que não esteja na tabela."""
    candidatas = [faixa for faixa in _carregar_faixas() if faixa["canal"] == canal]
    if not candidatas:
        canais_disponiveis = sorted({faixa["canal"] for faixa in _carregar_faixas()})
        raise ValueError(
            f"Canal '{canal}' não está em canais_e_taxas.json. Disponíveis: {canais_disponiveis}"
        )

    for faixa in candidatas:
        preco_ate = faixa["preco_ate"]
        dentro_da_faixa = preco_venda_reais >= Decimal(str(faixa["preco_de"])) and (
            preco_ate is None or preco_venda_reais <= Decimal(str(preco_ate))
        )
        if dentro_da_faixa:
            return TaxaAplicada(
                canal=canal,
                comissao_percentual=Decimal(str(faixa["comissao_percentual"])),
                taxa_fixa_reais=Decimal(str(faixa["taxa_fixa_reais"])),
                vendedor_paga_frete_gratis=faixa["vendedor_paga_frete_gratis"],
            )

    raise ValueError(f"Nenhuma faixa de '{canal}' cobre o preço R$ {preco_venda_reais}.")
