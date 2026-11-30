"""Alfred Análise Completa: olhar mercado e tendências antes de comprar, e preparar conteúdo."""

from __future__ import annotations

from mercado.pipeline import pontuar_oportunidade
from modos.base import Modo
from modos.registro import registrar

registrar(
    Modo(
        id="analise_completa",
        nome="Alfred Análise Completa",
        descricao="Analisa concorrência, anúncios pagos e tendências, cruza com a margem real e rascunha conteúdo.",
        objetivo="dizer se vale entrar num produto (mercado + margem real) antes de comprar, e preparar conteúdo.",
        prompt_sistema="""
Como agir neste modo:
- Para avaliar produtos ou tendências, chame `analisar_mercado` (concorrência, anúncios pagos, tendências e
  margem real). Fonte não configurada aparece em "avisos": diga quais fontes faltaram, sem inventar dado delas.
- Formato da resposta: oportunidades ranqueadas (score e veredito), evidências com fonte e data, viabilidade
  financeira (margem real ao preço de mercado) e próximos passos.
- Para conteúdo, chame `gerar_rascunhos_conteudo`, ou escreva roteiros e use `salvar_rascunho_conteudo`.
  É sempre RASCUNHO: nada é publicado, e roteiro não leva preço nem número que o usuário não deu.
""",
        ferramentas=("analisar_mercado", "gerar_rascunhos_conteudo", "salvar_rascunho_conteudo", "avaliar_compra"),
        pontuar=pontuar_oportunidade,
        ordem=3,
    )
)
