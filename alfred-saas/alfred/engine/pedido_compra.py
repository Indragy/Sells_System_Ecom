"""Gera o documento de pedido de compra pronto para enviar ao fornecedor
— a aba "Pedido de Compra" da Planilha_Compras_Profissional.xlsx, só que
sem precisar abrir Excel: o motor já sabe quais SKUs têm sugestão de
compra e de qual fornecedor, então monta o documento sozinho.

Puro texto/estrutura — nenhum número aqui é calculado, só formatado. A
quantidade e o custo de cada item já vêm prontos de `alfred.engine.formulas`.
"""
from __future__ import annotations

from decimal import Decimal

from pydantic import BaseModel, Field


class ItemPedido(BaseModel):
    sku: str
    produto: str
    quantidade: int = Field(gt=0)
    custo_unitario_reais: Decimal = Field(gt=0)

    @property
    def subtotal_reais(self) -> Decimal:
        return self.custo_unitario_reais * self.quantidade


class DadosFornecedor(BaseModel):
    nome: str
    contato: str | None = None
    whatsapp_ou_email: str | None = None
    condicao_pagamento: str | None = None


def gerar_pedido_compra_markdown(
    fornecedor: DadosFornecedor,
    itens: list[ItemPedido],
    numero_pedido: str,
    comprador: str,
    empresa: str,
) -> str:
    """Monta o pedido de compra em markdown — pronto para revisar e
    exportar/enviar. Levanta `ValueError` se não houver item algum (não
    faz sentido emitir um pedido vazio)."""
    if not itens:
        raise ValueError("Não há itens para gerar um pedido de compra.")

    valor_total = sum((item.subtotal_reais for item in itens), Decimal(0))

    linhas = [
        "# Pedido de Compra",
        "",
        f"**Nº do pedido:** {numero_pedido}  ",
        f"**Empresa:** {empresa}  ",
        f"**Comprador:** {comprador}  ",
        f"**Fornecedor:** {fornecedor.nome}  ",
    ]
    if fornecedor.contato:
        linhas.append(f"**Contato:** {fornecedor.contato}  ")
    if fornecedor.whatsapp_ou_email:
        linhas.append(f"**WhatsApp/E-mail:** {fornecedor.whatsapp_ou_email}  ")
    if fornecedor.condicao_pagamento:
        linhas.append(f"**Condição de pagamento:** {fornecedor.condicao_pagamento}  ")

    linhas += [
        "",
        "| SKU | Produto | Quantidade | Custo unit. (R$) | Subtotal (R$) |",
        "| --- | --- | --- | --- | --- |",
    ]
    for item in itens:
        linhas.append(
            f"| {item.sku} | {item.produto} | {item.quantidade} | "
            f"{item.custo_unitario_reais:.2f} | {item.subtotal_reais:.2f} |"
        )

    linhas += ["", f"**Valor total do pedido: R$ {valor_total:.2f}**"]
    return "\n".join(linhas)
