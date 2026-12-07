# Plano de Compras — 2026-09-16

_Números calculados em Python. Este sistema apenas recomenda — nenhuma compra é feita automaticamente._

- SKUs em risco crítico de ruptura: **2**
- Custo total estimado das compras sugeridas: **R$ 45.814,00**

## Saúde Financeira da Compra

- Faturamento do período analisado (60 dias): **R$ 281.252,97**
- Faturamento projetado para os próximos 30 dias (no ritmo atual de vendas): **R$ 140.626,48**
- Desembolso imediato necessário para fechar todos os pedidos sugeridos: **R$ 45.814,00**
- Saldo projetado após as compras: **R$ 94.812,48**
- Capital total imobilizado em estoque hoje: **R$ 108.479,50**
  - Desse total, **R$ 59.642,50** está parado em itens sem giro ("Excesso") — ver seção "Capital Parado" abaixo.
- O impacto mensal das compras sugeridas representa **32.6%** do faturamento projetado — classificação: **Saudável**.

## Compras Sugeridas

| SKU | Produto | Quantidade Sugerida | Fornecedor Recomendado | Custo Estimado | Urgência | Previsão (confiança) | Justificativa |
|---|---|---|---|---|---|---|---|
| SKU001 | Fone de Ouvido Bluetooth TWS | 308 | Fornecedor Alfa Eletrônicos | R$ 16.940,00 | Crítico | 9,0/dia (média) | Cobertura de 7.0 dia(s), menor que o lead time do fornecedor (20 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 10,7/dia, tendência de queda (0,84x), previsão 9,0/dia. |
| SKU008 | Caixa de Som Bluetooth Portátil | 264 | Fornecedor Alfa Eletrônicos | R$ 20.592,00 | Crítico | 8,2/dia (média) | Cobertura de 7.6 dia(s), menor que o lead time do fornecedor (20 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 9,2/dia, tendência de queda (0,89x), previsão 8,2/dia. |
| SKU002 | Power Bank 10000mAh | 111 | Fornecedor Beta Imports | R$ 6.882,00 | Atenção | 6,0/dia (média) | Estoque já atingiu o ponto de pedido (cobertura de 18.1 dias); ainda há tempo dentro do lead time de 15 dias, mas é hora de comprar. demanda base 4,6/dia, tendência de alta (1,30x), previsão 6,0/dia. |
| SKU016 | Suporte para Notebook | 40 | Fornecedor Beta Imports | R$ 1.400,00 | Atenção | 1,7/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 18.4 dias); ainda há tempo dentro do lead time de 15 dias, mas é hora de comprar. demanda base 1,3/dia, tendência de alta (1,34x), previsão 1,7/dia. |

## Previsão de Demanda — Atenção

_SKUs cuja previsão de demanda tem confiança baixa — a quantidade sugerida para eles merece uma revisão manual antes de confirmar a compra._

| SKU | Produto | Motivo |
|---|---|---|
| SKU016 | Suporte para Notebook | efeito do dia da semana (0.72) não aplicado: a compra cobre semanas inteiras |
| SKU006 | Mouse sem Fio 2.4GHz | efeito do dia da semana (1.03) não aplicado: a compra cobre semanas inteiras |
| SKU005 | Smartwatch Fitness X1 | efeito do dia da semana (1.09) não aplicado: a compra cobre semanas inteiras |
| SKU011 | Carregador Veicular Turbo USB-C | efeito do dia da semana (0.99) não aplicado: a compra cobre semanas inteiras |
| SKU018 | Anel de Luz LED para Selfie | efeito do dia da semana (0.94) não aplicado: a compra cobre semanas inteiras |
| SKU012 | Adaptador USB-C para P2 | efeito do dia da semana (0.94) não aplicado: a compra cobre semanas inteiras |
| SKU007 | Teclado Mecânico ABNT2 | efeito do dia da semana (1.26) não aplicado: a compra cobre semanas inteiras |
| SKU014 | Organizador de Cabos (kit) | efeito do dia da semana (0.79) não aplicado: a compra cobre semanas inteiras |
| SKU013 | Luminária de Mesa LED USB | efeito do dia da semana (0.97) não aplicado: a compra cobre semanas inteiras |
| SKU017 | Kit Limpeza para Eletrônicos | efeito do dia da semana (1.54) não aplicado: a compra cobre semanas inteiras |

## Pontos Críticos

- **SKU001 — Fone de Ouvido Bluetooth TWS**: ruptura estimada em 2026-09-24. Cobertura de 7.0 dia(s), menor que o lead time do fornecedor (20 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 10,7/dia, tendência de queda (0,84x), previsão 9,0/dia.
- **SKU008 — Caixa de Som Bluetooth Portátil**: ruptura estimada em 2026-09-24. Cobertura de 7.6 dia(s), menor que o lead time do fornecedor (20 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 9,2/dia, tendência de queda (0,89x), previsão 8,2/dia.

## Capital Parado (Excesso de Estoque)

_Itens sem giro recente, com estoque muito acima do normal — dinheiro parado que poderia estar em outro lugar._

| SKU | Produto | Estoque Atual | Capital Parado |
|---|---|---|---|
| SKU007 | Teclado Mecânico ABNT2 | 397 | R$ 47.640,00 |
| SKU013 | Luminária de Mesa LED USB | 322 | R$ 9.016,00 |
| SKU014 | Organizador de Cabos (kit) | 223 | R$ 2.118,50 |
| SKU017 | Kit Limpeza para Eletrônicos | 124 | R$ 868,00 |

## Alertas

- **SKU001** (A): Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Fornecedor Alfa Eletrônicos, leva 20 dias: falta de cerca de 13 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU001** (A): Curva A com um só fornecedor ativo: cadastre um fornecedor alternativo — se ele atrasar ou faltar, não há reposição para um dos produtos que mais faturam.
- **SKU008** (A): Nenhum fornecedor chega antes da ruptura (estoque para 8 dias). O mais rápido, Fornecedor Alfa Eletrônicos, leva 20 dias: falta de cerca de 12 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU008** (A): Curva A com um só fornecedor ativo: cadastre um fornecedor alternativo — se ele atrasar ou faltar, não há reposição para um dos produtos que mais faturam.
- **SKU002** (A): Curva A com um só fornecedor ativo: cadastre um fornecedor alternativo — se ele atrasar ou faltar, não há reposição para um dos produtos que mais faturam.
- **SKU003** (A): Curva A com um só fornecedor ativo: cadastre um fornecedor alternativo — se ele atrasar ou faltar, não há reposição para um dos produtos que mais faturam.
- **SKU006** (A): Curva A com um só fornecedor ativo: cadastre um fornecedor alternativo — se ele atrasar ou faltar, não há reposição para um dos produtos que mais faturam.
- **SKU005** (A): Curva A com um só fornecedor ativo: cadastre um fornecedor alternativo — se ele atrasar ou faltar, não há reposição para um dos produtos que mais faturam.
- **SKU007** (A): Curva A com um só fornecedor ativo: cadastre um fornecedor alternativo — se ele atrasar ou faltar, não há reposição para um dos produtos que mais faturam.

## Rastreabilidade das Sugestões

_De onde vem cada quantidade: dados usados, regra aplicada e escolha do fornecedor._

### SKU001 — Fone de Ouvido Bluetooth TWS
- **Dados usados:** venda média 10,27/dia (últimos 30 dias); previsão usada 10,27/dia; disponível 72; em trânsito 0; lead time 20 dias; segurança 72 (manual); pedido mínimo 100; caixa com 1.
- **Regra aplicada:** Posição de estoque 72 (disponível 72 + em trânsito 0) no ou abaixo do ponto de pedido 277,3 (= 10,27/dia × 20 dias de lead time + 72 de segurança): comprar. Necessidade = 10,27/dia × 30 dias + 72 de segurança − 72 = 308; pedido mínimo 100 → 308; caixa com 1 → 308 unidades.
- **Fornecedor escolhido:** Fornecedor Alfa Eletrônicos (custo total R$ 55,00/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Fornecedor Alfa Eletrônicos, leva 20 dias: falta de cerca de 13 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** nenhuma (fornecedor único cadastrado).

### SKU008 — Caixa de Som Bluetooth Portátil
- **Dados usados:** venda média 8,80/dia (últimos 30 dias); previsão usada 8,80/dia; disponível 67; em trânsito 0; lead time 20 dias; segurança 67 (manual); pedido mínimo 60; caixa com 1.
- **Regra aplicada:** Posição de estoque 67 (disponível 67 + em trânsito 0) no ou abaixo do ponto de pedido 243 (= 8,8/dia × 20 dias de lead time + 67 de segurança): comprar. Necessidade = 8,8/dia × 30 dias + 67 de segurança − 67 = 264; pedido mínimo 60 → 264; caixa com 1 → 264 unidades.
- **Fornecedor escolhido:** Fornecedor Alfa Eletrônicos (custo total R$ 78,00/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 8 dias). O mais rápido, Fornecedor Alfa Eletrônicos, leva 20 dias: falta de cerca de 12 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** nenhuma (fornecedor único cadastrado).

### SKU002 — Power Bank 10000mAh
- **Dados usados:** venda média 5,07/dia (últimos 30 dias); previsão usada 5,97/dia; disponível 108; em trânsito 0; lead time 15 dias; segurança 40 (manual); pedido mínimo 50; caixa com 1.
- **Regra aplicada:** Posição de estoque 108 (disponível 108 + em trânsito 0) no ou abaixo do ponto de pedido 129,5 (= 5,97/dia × 15 dias de lead time + 40 de segurança): comprar. Necessidade = 5,97/dia × 30 dias + 40 de segurança − 108 = 111; pedido mínimo 50 → 111; caixa com 1 → 111 unidades.
- **Fornecedor escolhido:** Fornecedor Beta Imports (custo total R$ 62,00/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** nenhuma (fornecedor único cadastrado).

### SKU016 — Suporte para Notebook
- **Dados usados:** venda média 1,50/dia (últimos 30 dias); previsão usada 1,74/dia; disponível 32; em trânsito 0; lead time 15 dias; segurança 12 (manual); pedido mínimo 40; caixa com 1.
- **Regra aplicada:** Posição de estoque 32 (disponível 32 + em trânsito 0) no ou abaixo do ponto de pedido 38,1 (= 1,74/dia × 15 dias de lead time + 12 de segurança): comprar. Necessidade = 1,74/dia × 30 dias + 12 de segurança − 32 = 32,2; pedido mínimo 40 → 40; caixa com 1 → 40 unidades.
- **Fornecedor escolhido:** Fornecedor Beta Imports (custo total R$ 35,00/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** nenhuma (fornecedor único cadastrado).