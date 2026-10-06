# Glossário do setor de compras

> Fonte: aba "Guia" da Planilha_Compras_Profissional.xlsx, seção 3.
> Corpus preparado para a Fase 4 (RAG) — ainda não ingerido em nenhum
> índice vetorial (essa infraestrutura chega com Postgres+pgvector).

- **SKU** (Stock Keeping Unit): código único de cada variação de produto
  (cor, tamanho, kit). Toda conta de compras é feita por SKU, nunca por
  "produto genérico".
- **VMD / Demanda média diária**: quantas unidades saem por dia, em
  média. É a base de todas as outras contas de estoque.
- **Lead time (tempo de reposição)**: dias entre fazer o pedido e o
  produto estar pronto para venda (inclui produção, frete, conferência,
  cadastro). Quanto maior, mais cedo é preciso pedir.
- **Estoque de segurança (ES)**: colchão extra para picos de venda ou
  atraso do fornecedor. Evita ruptura sem encher o depósito.
- **Ponto de pedido (PP)**: nível de estoque que dispara a compra.
  Chegou no PP → fazer pedido hoje.
- **Estoque alvo / máximo**: até quanto o estoque deve subir após a
  compra. Define o tamanho do pedido.
- **Posição de estoque (disponível)**: estoque físico + pedidos em
  trânsito. Sem somar o trânsito, a empresa compra em dobro.
- **Cobertura (dias de estoque)**: quantos dias o estoque dura no ritmo
  atual. Indicador nº 1 para reuniões de compras.
- **Ruptura (stockout)**: produto zerado com demanda ativa. No Mercado
  Livre e na Shopee, derruba o ranking do anúncio, além da venda perdida.
- **Curva ABC**: classificação de Pareto — A = ~20% dos itens que fazem
  ~80% do faturamento. Itens A nunca podem faltar; itens C podem ter
  estoque mais enxuto.
- **Giro de estoque**: quantas vezes o estoque "gira" no período = custo
  das vendas ÷ estoque médio. Giro baixo = dinheiro parado.
- **Lote econômico (EOQ)**: quantidade que minimiza custo de pedir +
  custo de armazenar. Usado quando o custo por pedido é relevante
  (frete fixo, importação).
- **Múltiplo / MOQ**: quantidade da caixa ou pedido mínimo do
  fornecedor. A sugestão de compra precisa respeitar a caixa fechada.
