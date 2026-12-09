---
id: importacao-prazo-e-lead-time
tema: importacao
marketplace: geral
fonte: texto próprio do Alfred (faixas de prazo são referências de mercado, a confirmar com o agente de cargas)
licenca: proprietária (Alfred)
versao: 1
data: 2026-12-09
validade: 2027-06-09
---

# Prazo de importação e planejamento de estoque

## O prazo total

O lead time de um produto importado soma várias etapas:

- produção do pedido no fornecedor;
- transporte até o porto/aeroporto de origem e embarque;
- trânsito internacional (marítimo é bem mais lento que aéreo);
- desembaraço aduaneiro (mais longo se cair em canal de conferência ou se
  faltar licença);
- frete até o depósito e conferência.

Para cargas marítimas da Ásia, o total costuma ficar entre 2 e 4 meses do
pedido ao estoque. Use o prazo real dos seus últimos embarques no cadastro do
fornecedor (coluna prazo_entrega_dias): o Alfred usa esse prazo no ponto de
pedido e no estoque de segurança.

## Ano Novo Chinês e outras paradas

Fábricas chinesas param por algumas semanas no Ano Novo Chinês (entre janeiro
e fevereiro) e a produção demora a voltar ao normal. Pedidos para o primeiro
trimestre precisam ser feitos antes. Feriados e congestionamento portuário
também atrasam.

## Como planejar o estoque

- O ponto de pedido de um importado é alto: com prazo de 90 dias, você
  precisa pedir quando ainda tem estoque para 3 meses mais a segurança.
- Prazo que varia muito pede estoque de segurança maior; o Alfred calcula
  pela variação do prazo quando ela é informada.
- Para datas fortes (Black Friday, Natal), conte o prazo de trás para frente:
  o pedido sai meses antes. Se o histórico não tem a data, informe o reforço
  esperado no chat.
- Combine com um fornecedor nacional para reposição rápida dos itens que
  podem faltar antes do próximo embarque.
