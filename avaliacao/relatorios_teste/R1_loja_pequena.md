<!-- Relatório de TESTE gerado pelo Alfred SEM a parte de IA (modo sem chave). Dados fictícios: Loja pequena: 25 SKUs, 120 dias, 2 canais; semente 11; referência 2026-11-01. Tempo de geração: 0.2 s. -->

# Análise de Vendas — 2026-11-01

_Números calculados em Python (médias móveis de 7/14/30 dias, por canal e total) — não recalculados nem reescritos pela IA._

| SKU | Produto | Vel. 7d (un/dia) | Vel. 14d | Vel. 30d | Vel. Referência |
|---|---|---|---|---|---|
| SKU0022 | Produto 22 | 24.14 | 21.43 | 20.07 | 21.03 |
| SKU0019 | Produto 19 | 22.00 | 19.71 | 18.90 | 18.38 |
| SKU0020 | Produto 20 | 13.29 | 12.29 | 11.13 | 12.02 |
| SKU0023 | Produto 23 | 7.71 | 8.50 | 8.27 | 9.05 |
| SKU0005 | Produto 5 | 6.71 | 6.64 | 7.77 | 7.24 |
| SKU0009 | Produto 9 | 4.71 | 4.71 | 4.03 | 3.49 |
| SKU0024 | Produto 24 | 2.71 | 3.43 | 3.47 | 3.24 |
| SKU0012 | Produto 12 | 2.43 | 3.86 | 3.73 | 3.04 |
| SKU0017 | Produto 17 | 4.29 | 3.57 | 3.13 | 2.82 |
| SKU0025 | Produto 25 | 2.14 | 1.86 | 1.90 | 2.53 |
| SKU0006 | Produto 6 | 1.86 | 1.86 | 1.57 | 1.68 |
| SKU0011 | Produto 11 | 2.14 | 2.14 | 2.33 | 1.61 |
| SKU0015 | Produto 15 | 2.29 | 2.86 | 2.77 | 1.61 |
| SKU0002 | Produto 2 | 0.86 | 1.43 | 1.90 | 1.32 |
| SKU0021 | Produto 21 | 1.86 | 1.64 | 1.63 | 1.14 |
| SKU0008 | Produto 8 | 1.00 | 1.21 | 1.30 | 1.09 |
| SKU0013 | Produto 13 | 1.14 | 1.14 | 0.97 | 1.05 |
| SKU0018 | Produto 18 | 0.14 | 0.43 | 0.83 | 0.59 |
| SKU0014 | Produto 14 | 1.00 | 0.93 | 1.13 | 0.56 |
| SKU0010 | Produto 10 | 0.29 | 0.36 | 0.23 | 0.30 |
| SKU0004 | Produto 4 | 0.43 | 0.36 | 0.23 | 0.25 |
| SKU0007 | Produto 7 | 0.14 | 0.07 | 0.17 | 0.21 |
| SKU0016 | Produto 16 | 0.00 | 0.00 | 0.13 | 0.20 |
| SKU0003 | Produto 3 | 0.00 | 0.00 | 0.13 | 0.16 |
| SKU0001 | Produto 1 | 0.29 | 0.21 | 0.33 | 0.00 |

## Destaques
Maior velocidade de venda: SKU0022 (Produto 22), SKU0019 (Produto 19), SKU0020 (Produto 20).

SKUs sem vendas recentes (fora das janelas de 7/14/30 dias): SKU0001 (Produto 1).

---

# Análise de Estoque — 2026-11-01

_Cobertura calculada em Python (estoque atual / velocidade de referência) — não recalculada nem reescrita pela IA._

| SKU | Produto | Estoque Atual | Estoque Mínimo | Cobertura (dias) | Ruptura Estimada | Classificação |
|---|---|---|---|---|---|---|
| SKU0003 | Produto 3 | 0 | 3 | 0.0 | 2026-11-01 | Crítico |
| SKU0004 | Produto 4 | 0 | 4 | 0.0 | 2026-11-01 | Crítico |
| SKU0025 | Produto 25 | 6 | 4 | 2.4 | 2026-11-03 | Crítico |
| SKU0009 | Produto 9 | 12 | 8 | 3.4 | 2026-11-04 | Crítico |
| SKU0020 | Produto 20 | 80 | 36 | 6.7 | 2026-11-07 | Crítico |
| SKU0014 | Produto 14 | 6 | 9 | 10.7 | 2026-11-11 | Crítico |
| SKU0006 | Produto 6 | 20 | 8 | 11.9 | 2026-11-12 | Crítico |
| SKU0007 | Produto 7 | 3 | 3 | 14.3 | 2026-11-15 | Crítico |
| SKU0021 | Produto 21 | 20 | 7 | 17.6 | 2026-11-18 | Crítico |
| SKU0008 | Produto 8 | 20 | 9 | 18.3 | 2026-11-19 | Crítico |
| SKU0013 | Produto 13 | 20 | 3 | 19.1 | 2026-11-20 | OK |
| SKU0010 | Produto 10 | 6 | 2 | 20.3 | 2026-11-21 | OK |
| SKU0011 | Produto 11 | 40 | 19 | 24.8 | 2026-11-25 | Crítico |
| SKU0015 | Produto 15 | 40 | 6 | 24.9 | 2026-11-25 | OK |
| SKU0019 | Produto 19 | 525 | 69 | 28.6 | 2026-11-29 | Crítico |
| SKU0016 | Produto 16 | 10 | 2 | 50.1 | 2026-12-21 | OK |
| SKU0002 | Produto 2 | 70 | 10 | 53.2 | 2026-12-24 | OK |
| SKU0018 | Produto 18 | 35 | 3 | 59.7 | 2026-12-30 | OK |
| SKU0022 | Produto 22 | 1350 | 37 | 64.2 | 2027-01-04 | Excesso |
| SKU0023 | Produto 23 | 720 | 20 | 79.6 | 2027-01-19 | Excesso |
| SKU0005 | Produto 5 | 720 | 39 | 99.4 | 2027-02-08 | Excesso |
| SKU0024 | Produto 24 | 360 | 14 | 111.0 | 2027-02-19 | Excesso |
| SKU0012 | Produto 12 | 360 | 16 | 118.4 | 2027-02-27 | Excesso |
| SKU0017 | Produto 17 | 400 | 9 | 141.9 | 2027-03-22 | Excesso |
| SKU0001 | Produto 1 | 60 | 5 | N/D | NaT | Excesso |

---

# Plano de Compras — 2026-11-01

_Números calculados em Python. Este sistema apenas recomenda — nenhuma compra é feita automaticamente._

- SKUs em risco crítico de ruptura: **12**
- Custo total estimado das compras sugeridas: **R$ 254.158,31**

## Saúde Financeira da Compra

- Faturamento do período analisado (120 dias): **R$ 2.649.602,32**
- Faturamento projetado para os próximos 30 dias (no ritmo atual de vendas): **R$ 662.400,58**
- Desembolso imediato necessário para fechar todos os pedidos sugeridos: **R$ 254.158,31**
- Impacto mensal equivalente: **R$ 135.330,83** — quando o pedido mínimo de um fornecedor obriga a comprar mais do que o necessário para 30 dias, essa compra dura mais tempo em estoque; por isso o custo é rateado pelo período real que ela cobre, em vez de jogado inteiro contra um único mês de faturamento (o que exageraria o risco).
- Saldo projetado após as compras: **R$ 527.069,75**
- Capital total imobilizado em estoque hoje: **R$ 648.901,26**
  - Desse total, **R$ 570.285,10** está parado em itens sem giro ("Excesso") — ver seção "Capital Parado" abaixo.
- O impacto mensal das compras sugeridas representa **20.4%** do faturamento projetado — classificação: **Saudável**.
  - O desembolso imediato pode parecer alto isoladamente, mas como essas compras vão durar vários meses em estoque, o impacto real no caixa mensal é saudável.

## Compras Sugeridas

| SKU | Produto | Quantidade Sugerida | Fornecedor Recomendado | Custo Estimado | Urgência | Previsão (confiança) | Justificativa |
|---|---|---|---|---|---|---|---|
| SKU0003 | Produto 3 | 50 | Fornecedor C | R$ 3.086,00 | Crítico | 0,2/dia (baixa) | Estoque zerado com demanda ativa; compra necessária imediatamente. Demanda intermitente (poucos dias de venda) — previsão de 0,2/dia pelo método Croston/SBA. |
| SKU0004 | Produto 4 | 16 | Fornecedor D | R$ 1.446,72 | Crítico | 0,3/dia (baixa) | Estoque zerado com demanda ativa; compra necessária imediatamente. Demanda intermitente (poucos dias de venda) — previsão de 0,3/dia pelo método Croston/SBA. |
| SKU0025 | Produto 25 | 500 | Fornecedor A | R$ 47.810,00 | Crítico | 2,5/dia (baixa) | Cobertura de 2.4 dia(s), menor que o lead time do fornecedor (7 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 2,0/dia, tendência de alta (1,23x), fator sazonal do dia da semana 1,03, previsão 2,5/dia. |
| SKU0009 | Produto 9 | 101 | Fornecedor A | R$ 14.620,76 | Crítico | 3,5/dia (média) | Cobertura de 3.4 dia(s), menor que o lead time do fornecedor (7 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 4,0/dia, tendência de queda (0,89x), fator sazonal do dia da semana 0,98, previsão 3,5/dia. |
| SKU0020 | Produto 20 | 498 | Fornecedor E | R$ 83.654,04 | Crítico | 12,0/dia (média) | Cobertura de 6.7 dia(s), menor que o lead time do fornecedor (45 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 9,0/dia, tendência de alta (1,28x), fator sazonal do dia da semana 1,05, previsão 12,0/dia. |
| SKU0014 | Produto 14 | 20 | Fornecedor F | R$ 1.638,00 | Crítico | 0,6/dia (baixa) | Cobertura de 10.7 dia(s), menor que o lead time do fornecedor (25 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 1,0/dia, tendência de queda (0,50x), fator sazonal do dia da semana 1,12, previsão 0,6/dia. |
| SKU0006 | Produto 6 | 500 | Fornecedor F | R$ 32.370,00 | Crítico | 1,7/dia (baixa) | Cobertura de 11.9 dia(s), menor que o lead time do fornecedor (25 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 2,0/dia, tendência de queda (0,86x), fator sazonal do dia da semana 0,98, previsão 1,7/dia. |
| SKU0007 | Produto 7 | 100 | Fornecedor G | R$ 13.785,00 | Crítico | 0,2/dia (baixa) | Cobertura de 14.3 dia(s), menor que o lead time do fornecedor (25 dias) — risco de ruptura antes da chegada de um novo pedido. Demanda intermitente (poucos dias de venda) — previsão de 0,2/dia pelo método Croston/SBA. |
| SKU0021 | Produto 21 | 50 | Fornecedor E | R$ 2.150,00 | Crítico | 1,1/dia (baixa) | Cobertura de 17.6 dia(s), menor que o lead time do fornecedor (25 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 1,0/dia, tendência de alta (1,50x), fator sazonal do dia da semana 0,76, previsão 1,1/dia. |
| SKU0008 | Produto 8 | 55 | Fornecedor H | R$ 3.954,50 | Crítico | 1,1/dia (baixa) | Cobertura de 18.3 dia(s), menor que o lead time do fornecedor (60 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 1,0/dia, tendência de alta (1,16x), fator sazonal do dia da semana 0,95, previsão 1,1/dia. |
| SKU0011 | Produto 11 | 52 | Fornecedor C | R$ 2.806,96 | Crítico | 1,6/dia (baixa) | Cobertura de 24.8 dia(s), menor que o lead time do fornecedor (45 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 3,0/dia, tendência de queda (0,50x), fator sazonal do dia da semana 1,07, previsão 1,6/dia. |
| SKU0019 | Produto 19 | 647 | Fornecedor C | R$ 46.836,33 | Crítico | 18,4/dia (média) | Cobertura de 28.6 dia(s), menor que o lead time do fornecedor (60 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 17,0/dia, tendência de alta (1,11x), fator sazonal do dia da semana 0,97, previsão 18,4/dia. |

## Previsão de Demanda — Atenção

_SKUs cuja previsão de demanda tem confiança baixa — a quantidade sugerida para eles merece uma revisão manual antes de confirmar a compra._

| SKU | Produto | Motivo |
|---|---|---|
| SKU0003 | Produto 3 | demanda intermitente (poucos dias de venda) — previsão pelo método Croston/SBA |
| SKU0004 | Produto 4 | demanda intermitente (poucos dias de venda) — previsão pelo método Croston/SBA |
| SKU0025 | Produto 25 | histórico curto ou previsão com erro histórico alto |
| SKU0014 | Produto 14 | histórico curto ou previsão com erro histórico alto |
| SKU0006 | Produto 6 | histórico curto ou previsão com erro histórico alto |
| SKU0007 | Produto 7 | demanda intermitente (poucos dias de venda) — previsão pelo método Croston/SBA |
| SKU0021 | Produto 21 | histórico curto ou previsão com erro histórico alto |
| SKU0008 | Produto 8 | histórico curto ou previsão com erro histórico alto |
| SKU0011 | Produto 11 | histórico curto ou previsão com erro histórico alto |
| SKU0013 | Produto 13 | histórico curto ou previsão com erro histórico alto |
| SKU0010 | Produto 10 | demanda intermitente (poucos dias de venda) — previsão pelo método Croston/SBA |
| SKU0015 | Produto 15 | histórico curto ou previsão com erro histórico alto |
| SKU0016 | Produto 16 | demanda intermitente (poucos dias de venda) — previsão pelo método Croston/SBA |
| SKU0002 | Produto 2 | histórico curto ou previsão com erro histórico alto |
| SKU0018 | Produto 18 | histórico curto ou previsão com erro histórico alto |
| SKU0017 | Produto 17 | histórico curto ou previsão com erro histórico alto |
| SKU0001 | Produto 1 | histórico curto ou previsão com erro histórico alto |

## Pontos Críticos

- **SKU0003 — Produto 3**: ruptura estimada em 2026-11-01. Estoque zerado com demanda ativa; compra necessária imediatamente. Demanda intermitente (poucos dias de venda) — previsão de 0,2/dia pelo método Croston/SBA.
  - Fornecedores disponíveis: Fornecedor C (custo R$ 61,72, lead time 60d); Fornecedor D (custo R$ 66,54, lead time 25d); Fornecedor E (custo R$ 72,05, lead time 60d).
- **SKU0004 — Produto 4**: ruptura estimada em 2026-11-01. Estoque zerado com demanda ativa; compra necessária imediatamente. Demanda intermitente (poucos dias de venda) — previsão de 0,3/dia pelo método Croston/SBA.
- **SKU0025 — Produto 25**: ruptura estimada em 2026-11-03. Cobertura de 2.4 dia(s), menor que o lead time do fornecedor (7 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 2,0/dia, tendência de alta (1,23x), fator sazonal do dia da semana 1,03, previsão 2,5/dia.
- **SKU0009 — Produto 9**: ruptura estimada em 2026-11-04. Cobertura de 3.4 dia(s), menor que o lead time do fornecedor (7 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 4,0/dia, tendência de queda (0,89x), fator sazonal do dia da semana 0,98, previsão 3,5/dia.
- **SKU0020 — Produto 20**: ruptura estimada em 2026-11-07. Cobertura de 6.7 dia(s), menor que o lead time do fornecedor (45 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 9,0/dia, tendência de alta (1,28x), fator sazonal do dia da semana 1,05, previsão 12,0/dia.
  - Fornecedores disponíveis: Fornecedor E (custo R$ 167,98, lead time 45d); Fornecedor F (custo R$ 192,97, lead time 7d); Fornecedor D (custo R$ 200,08, lead time 25d).
- **SKU0014 — Produto 14**: ruptura estimada em 2026-11-11. Cobertura de 10.7 dia(s), menor que o lead time do fornecedor (25 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 1,0/dia, tendência de queda (0,50x), fator sazonal do dia da semana 1,12, previsão 0,6/dia.
- **SKU0006 — Produto 6**: ruptura estimada em 2026-11-12. Cobertura de 11.9 dia(s), menor que o lead time do fornecedor (25 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 2,0/dia, tendência de queda (0,86x), fator sazonal do dia da semana 0,98, previsão 1,7/dia.
- **SKU0007 — Produto 7**: ruptura estimada em 2026-11-15. Cobertura de 14.3 dia(s), menor que o lead time do fornecedor (25 dias) — risco de ruptura antes da chegada de um novo pedido. Demanda intermitente (poucos dias de venda) — previsão de 0,2/dia pelo método Croston/SBA.
- **SKU0021 — Produto 21**: ruptura estimada em 2026-11-18. Cobertura de 17.6 dia(s), menor que o lead time do fornecedor (25 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 1,0/dia, tendência de alta (1,50x), fator sazonal do dia da semana 0,76, previsão 1,1/dia.
  - Fornecedores disponíveis: Fornecedor E (custo R$ 43,00, lead time 25d); Fornecedor F (custo R$ 46,89, lead time 45d); Fornecedor G (custo R$ 47,95, lead time 25d).
- **SKU0008 — Produto 8**: ruptura estimada em 2026-11-19. Cobertura de 18.3 dia(s), menor que o lead time do fornecedor (60 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 1,0/dia, tendência de alta (1,16x), fator sazonal do dia da semana 0,95, previsão 1,1/dia.
- **SKU0011 — Produto 11**: ruptura estimada em 2026-11-25. Cobertura de 24.8 dia(s), menor que o lead time do fornecedor (45 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 3,0/dia, tendência de queda (0,50x), fator sazonal do dia da semana 1,07, previsão 1,6/dia.
- **SKU0019 — Produto 19**: ruptura estimada em 2026-11-29. Cobertura de 28.6 dia(s), menor que o lead time do fornecedor (60 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 17,0/dia, tendência de alta (1,11x), fator sazonal do dia da semana 0,97, previsão 18,4/dia.
  - Fornecedores disponíveis: Fornecedor C (custo R$ 72,39, lead time 60d); Fornecedor D (custo R$ 78,97, lead time 7d).

## Capital Parado (Excesso de Estoque)

_Itens sem giro recente, com estoque muito acima do normal — dinheiro parado que poderia estar em outro lugar._

| SKU | Produto | Estoque Atual | Capital Parado |
|---|---|---|---|
| SKU0022 | Produto 22 | 1350 | R$ 183.667,50 |
| SKU0023 | Produto 23 | 720 | R$ 126.216,00 |
| SKU0005 | Produto 5 | 720 | R$ 93.261,60 |
| SKU0017 | Produto 17 | 400 | R$ 77.044,00 |
| SKU0024 | Produto 24 | 360 | R$ 62.848,80 |
| SKU0012 | Produto 12 | 360 | R$ 22.071,60 |
| SKU0001 | Produto 1 | 60 | R$ 5.175,60 |