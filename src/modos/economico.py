"""Alfred Econômico: comprar pelo menor custo total por unidade."""

from __future__ import annotations

from modos.base import Modo
from modos.registro import registrar


def pontuar(item: dict, parametros: dict) -> float:
    """Menor custo desembarcado por unidade = melhor (pontuação maior)."""
    custo = item.get("custo_desembarcado_unitario")
    return -float(custo) if custo is not None else float("-inf")


registrar(
    Modo(
        id="economico",
        nome="Alfred Econômico",
        descricao="Sugere compras com o menor custo total por unidade, respeitando MOQ e cobertura máxima.",
        objetivo="sugerir quantidade e fornecedor com o menor custo desembarcado por unidade.",
        prompt_sistema="""
Como agir neste modo:
- Para comparar fornecedores, preços por faixa, MOQ, frete, impostos ou prazo, chame `calcular_cotacao`.
  Se o usuário citar um SKU já analisado, passe o `sku` para a ferramenta usar a demanda e o estoque calculados.
- Formato da resposta: tabela comparativa (fornecedor, quantidade, custo desembarcado/un., custo total, cobertura),
  depois a recomendação (fornecedor e quantidade) e a economia estimada em R$ e % que a ferramenta devolveu.
- Se houver alerta de capital parado, destaque e sugira uma quantidade menor ou outro fornecedor.
- Lembre que a compra só acontece se o usuário aprovar; ofereça a tela Ferramentas > Cotação para editar os dados.
""",
        ferramentas=("calcular_cotacao",),
        pontuar=pontuar,
        ordem=1,
    )
)
