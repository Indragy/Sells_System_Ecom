---
id: regras-de-calculo-do-alfred
tema: alfred
marketplace: geral
fonte: texto próprio do Alfred
licenca: proprietária (Alfred)
versao: 1
data: 2026-11-11
validade: 2027-11-11
---

# Como o Alfred calcula a sugestão de compra

## Venda média, cobertura e ponto de pedido

A base é a venda média diária dos últimos 30 dias (unidades ÷ 30), com
pedidos cancelados excluídos e pedidos duplicados contados uma vez. A
previsão pode ajustar essa taxa por tendência ou evento comercial, mas nunca
fica abaixo da média de 30 dias e, sem evento, não passa de 1,25 vez a base.
Cobertura = estoque disponível ÷ venda média. Ponto de pedido = venda média ×
lead time + estoque de segurança.

## Quando e quanto comprar

Compra-se quando a posição de estoque (disponível + em trânsito) está no
ponto de pedido ou abaixo. A quantidade cobre o maior entre 30 dias e o lead
time, mais o estoque de segurança, menos a posição; depois respeita o pedido
mínimo e arredonda para a caixa fechada. Se o pedido mínimo obriga a comprar
estoque para mais de 90 dias, o Alfred alerta o capital parado.

## Escolha do fornecedor

Primeiro saem os inativos e os que chegariam depois da ruptura. Entre os que
sobram, vence o menor custo total (preço + impostos + frete); em empate, o
menor prazo de entrega e depois o maior prazo de pagamento. Se nenhum chega a
tempo, o Alfred indica o mais rápido e alerta a ruptura provável. Curva A com
um só fornecedor ativo gera alerta para cadastrar uma alternativa.
