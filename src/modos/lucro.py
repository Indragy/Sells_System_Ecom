"""Alfred Lucro Máximo: comprar pela rentabilidade real e pela saúde do caixa."""

from __future__ import annotations

from modos.base import Modo
from modos.registro import registrar


def pontuar(item: dict, parametros: dict) -> float:
    """Usa o score do ranking (margem, ROI, giro, payback e caixa); bloqueado vale menos que qualquer aprovável."""
    if item.get("decisao") == "bloqueado":
        return -1.0
    return float(item.get("score") or 0.0)


registrar(
    Modo(
        id="lucro_maximo",
        nome="Alfred Lucro Máximo",
        descricao="Ranqueia produtos pela rentabilidade real e bloqueia compras que ferem margem, payback ou caixa.",
        objetivo="sugerir o que comprar pela rentabilidade real (margem, ROI, giro, payback) sem pôr o caixa em risco.",
        prompt_sistema="""
Como agir neste modo:
- Para "o que vale mais a pena comprar", chame `ranquear_produtos` (usa os SKUs da análise atual).
- Para avaliar uma compra específica com números do usuário, chame `avaliar_compra`.
- Formato da resposta: ranking curto (posição, produto, score, margem, ROI, payback), a projeção do caixa
  (menor saldo no cenário conservador), os riscos e a decisão sugerida (aprovável ou bloqueada).
- Se a ferramenta bloquear, NÃO recomende a compra: explique o motivo e apresente os ajustes calculados
  (menor quantidade, preço mínimo, custo máximo de outro fornecedor). Lembre que a aprovação é na interface.
""",
        ferramentas=("ranquear_produtos", "avaliar_compra", "calcular_cotacao"),
        pontuar=pontuar,
        ordem=2,
    )
)
