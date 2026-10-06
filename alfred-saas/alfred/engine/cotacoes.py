"""Comparação de cotações por custo pousado (preço + frete) — a lacuna
encontrada na aba "Cotações" da Planilha_Compras_Profissional.xlsx.

`comparar_fornecedores` (motor existente, já no Alfred de produção) só
compara `custo_unitario` de fornecedores já cadastrados. Isso ignora o
frete — dois fornecedores com o mesmo preço podem ter custo final bem
diferente — e não serve para cotar um fornecedor novo (ainda não
cadastrado) antes de fechar negócio. Este módulo resolve só esse caso:
comparação ad-hoc de propostas, com ou sem cadastro prévio.
"""
from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field


class PropostaCotacao(BaseModel):
    """Uma proposta de um fornecedor para uma quantidade específica de um
    SKU. `fornecedor_cadastrado` é só informativo (para o usuário saber
    que ainda precisa cadastrar o fornecedor se for escolhido) — a
    comparação funciona igual com ou sem cadastro."""

    fornecedor: str
    fornecedor_cadastrado: bool = True
    preco_unitario_reais: Decimal = Field(gt=0)
    quantidade: int = Field(gt=0)
    frete_total_reais: Decimal = Field(ge=0)
    prazo_dias: int = Field(ge=0)

    @property
    def custo_pousado_total_reais(self) -> Decimal:
        """Preço × quantidade + frete — o custo real de receber o
        pedido, não só o preço de tabela."""
        return self.preco_unitario_reais * self.quantidade + self.frete_total_reais

    @property
    def custo_pousado_unitario_reais(self) -> Decimal:
        return self.custo_pousado_total_reais / self.quantidade


class ResultadoCotacao(BaseModel):
    melhor_proposta: PropostaCotacao
    propostas_ordenadas: list[PropostaCotacao]
    motivo: str


def comparar_cotacoes(propostas: list[PropostaCotacao]) -> ResultadoCotacao:
    """Ordena por custo pousado total (preço×quantidade + frete); em
    empate, desempata pelo menor prazo de entrega — mesma regra da aba
    Cotações ("use o prazo para desempatar")."""
    if not propostas:
        raise ValueError("Nenhuma proposta para comparar.")

    ordenadas = sorted(propostas, key=lambda p: (p.custo_pousado_total_reais, p.prazo_dias))
    melhor = ordenadas[0]

    ha_empate = (
        len(ordenadas) > 1
        and melhor.custo_pousado_total_reais == ordenadas[1].custo_pousado_total_reais
    )
    if ha_empate:
        motivo = (
            f"Empate em custo pousado (R$ {melhor.custo_pousado_total_reais}) — "
            f"decidido pelo menor prazo ({melhor.prazo_dias} dias)."
        )
    else:
        motivo = f"Menor custo pousado total: R$ {melhor.custo_pousado_total_reais}."

    return ResultadoCotacao(melhor_proposta=melhor, propostas_ordenadas=ordenadas, motivo=motivo)
