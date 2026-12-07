# Plano de Compras — 2026-11-30

_Números calculados em Python. Este sistema apenas recomenda — nenhuma compra é feita automaticamente._

- SKUs em risco crítico de ruptura: **106**
- Custo total estimado das compras sugeridas: **R$ 991.875,31**

## Saúde Financeira da Compra

- Faturamento do período analisado (90 dias): **R$ 30.398.742,08**
- Faturamento projetado para os próximos 30 dias (no ritmo atual de vendas): **R$ 10.132.914,03**
- Desembolso imediato necessário para fechar todos os pedidos sugeridos: **R$ 991.875,31**
- Impacto mensal equivalente: **R$ 973.011,89** — quando o pedido mínimo de um fornecedor obriga a comprar mais do que o necessário para 30 dias, essa compra dura mais tempo em estoque; por isso o custo é rateado pelo período real que ela cobre, em vez de jogado inteiro contra um único mês de faturamento (o que exageraria o risco).
- Saldo projetado após as compras: **R$ 9.159.902,14**
- Capital total imobilizado em estoque hoje: **R$ 3.153.319,68**
  - Desse total, **R$ 553.601,86** está parado em itens sem giro ("Excesso") — ver seção "Capital Parado" abaixo.
- O impacto mensal das compras sugeridas representa **9.6%** do faturamento projetado — classificação: **Saudável**.
  - O desembolso imediato pode parecer alto isoladamente, mas como essas compras vão durar vários meses em estoque, o impacto real no caixa mensal é saudável.

## Compras Sugeridas

| SKU | Produto | Quantidade Sugerida | Fornecedor Recomendado | Custo Estimado | Urgência | Previsão (confiança) | Justificativa |
|---|---|---|---|---|---|---|---|
| SKU00464 | Produto 464 | 183 | Alfa | R$ 14.541,18 | Crítico | 4,6/dia (baixa) | Cobertura de 0.4 dia(s), menor que o lead time do fornecedor (15 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,3/dia, tendência de queda (0,88x), previsão 4,6/dia. |
| SKU00103 | Produto 103 | 162 | Beta | R$ 9.528,84 | Crítico | 3,6/dia (baixa) | Cobertura de 0.4 dia(s), menor que o lead time do fornecedor (21 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 4,7/dia, tendência de queda (0,77x), previsão 3,6/dia. |
| SKU00302 | Produto 302 | 138 | Beta | R$ 6.284,52 | Crítico | 2,3/dia (baixa) | Cobertura de 0.8 dia(s), menor que o lead time do fornecedor (13 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 4,6/dia, tendência de queda (0,50x), previsão 2,3/dia. |
| SKU00414 | Produto 414 | 197 | Beta | R$ 14.180,06 | Crítico | 5,7/dia (baixa) | Cobertura de 1.2 dia(s), menor que o lead time do fornecedor (16 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,4/dia, tendência de alta (1,07x), previsão 5,7/dia. |
| SKU00368 | Produto 368 | 224 | Beta | R$ 2.047,36 | Crítico | 6,6/dia (baixa) | Cobertura de 1.2 dia(s), menor que o lead time do fornecedor (20 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,0/dia, tendência de alta (1,09x), previsão 6,6/dia. |
| SKU00453 | Produto 453 | 210 | Beta | R$ 15.699,60 | Crítico | 6,3/dia (baixa) | Cobertura de 1.4 dia(s), menor que o lead time do fornecedor (18 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 4,7/dia, tendência de alta (1,34x), previsão 6,3/dia. |
| SKU00271 | Produto 271 | 180 | Alfa | R$ 12.450,60 | Crítico | 4,5/dia (baixa) | Cobertura de 1.6 dia(s), menor que o lead time do fornecedor (6 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de queda (0,77x), previsão 4,5/dia. |
| SKU00384 | Produto 384 | 245 | Beta | R$ 2.653,35 | Crítico | 7,4/dia (baixa) | Cobertura de 1.6 dia(s), menor que o lead time do fornecedor (21 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,4/dia, tendência de alta (1,15x), previsão 7,4/dia. |
| SKU00169 | Produto 169 | 179 | Beta | R$ 10.763,27 | Crítico | 5,4/dia (baixa) | Cobertura de 1.7 dia(s), menor que o lead time do fornecedor (14 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,1/dia, tendência de alta (1,05x), previsão 5,4/dia. |
| SKU00396 | Produto 396 | 313 | Alfa | R$ 3.799,82 | Crítico | 9,9/dia (baixa) | Cobertura de 1.7 dia(s), menor que o lead time do fornecedor (15 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,6/dia, tendência de alta (1,50x), previsão 9,9/dia. |
| SKU00428 | Produto 428 | 186 | Alfa | R$ 3.072,72 | Crítico | 5,1/dia (baixa) | Cobertura de 1.8 dia(s), menor que o lead time do fornecedor (20 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,8/dia, tendência de queda (0,89x), previsão 5,1/dia. |
| SKU00327 | Produto 327 | 191 | Beta | R$ 9.742,91 | Crítico | 5,7/dia (baixa) | Cobertura de 2.5 dia(s), menor que o lead time do fornecedor (20 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, previsão 5,7/dia. |
| SKU00249 | Produto 249 | 177 | Beta | R$ 13.225,44 | Crítico | 2,8/dia (baixa) | Cobertura de 3.1 dia(s), menor que o lead time do fornecedor (25 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, tendência de queda (0,50x), previsão 2,8/dia. |
| SKU00149 | Produto 149 | 227 | Beta | R$ 17.506,24 | Crítico | 5,9/dia (baixa) | Cobertura de 3.2 dia(s), menor que o lead time do fornecedor (16 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,6/dia, tendência de queda (0,90x), previsão 5,9/dia. |
| SKU00351 | Produto 351 | 158 | Alfa | R$ 5.553,70 | Crítico | 5,3/dia (baixa) | Cobertura de 3.2 dia(s), menor que o lead time do fornecedor (5 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,3/dia, previsão 5,3/dia. |
| SKU00386 | Produto 386 | 236 | Alfa | R$ 6.402,68 | Crítico | 7,7/dia (baixa) | Cobertura de 3.5 dia(s), menor que o lead time do fornecedor (21 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, tendência de alta (1,35x), previsão 7,7/dia. |
| SKU00216 | Produto 216 | 260 | Alfa | R$ 2.657,20 | Crítico | 8,2/dia (baixa) | Cobertura de 3.6 dia(s), menor que o lead time do fornecedor (12 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,9/dia, tendência de alta (1,19x), previsão 8,2/dia. |
| SKU00279 | Produto 279 | 262 | Beta | R$ 8.072,22 | Crítico | 8,6/dia (baixa) | Cobertura de 3.8 dia(s), menor que o lead time do fornecedor (19 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 7,2/dia, tendência de alta (1,19x), previsão 8,6/dia. |
| SKU00278 | Produto 278 | 180 | Beta | R$ 7.950,60 | Crítico | 5,3/dia (baixa) | Cobertura de 4.4 dia(s), menor que o lead time do fornecedor (19 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de queda (0,91x), previsão 5,3/dia. |
| SKU00000 | Produto 0 | 215 | Alfa | R$ 15.062,90 | Crítico | 7,6/dia (baixa) | Cobertura de 4.6 dia(s), menor que o lead time do fornecedor (7 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,4/dia, tendência de alta (1,20x), previsão 7,6/dia. |
| SKU00245 | Produto 245 | 210 | Alfa | R$ 10.275,30 | Crítico | 5,2/dia (baixa) | Cobertura de 4.7 dia(s), menor que o lead time do fornecedor (13 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,4/dia, tendência de queda (0,82x), previsão 5,2/dia. |
| SKU00017 | Produto 17 | 278 | Alfa | R$ 21.172,48 | Crítico | 10,4/dia (baixa) | Cobertura de 5.0 dia(s), menor que o lead time do fornecedor (10 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,9/dia, tendência de alta (1,50x), previsão 10,4/dia. |
| SKU00217 | Produto 217 | 194 | Beta | R$ 2.597,66 | Crítico | 7,0/dia (baixa) | Cobertura de 5.5 dia(s), menor que o lead time do fornecedor (10 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 4,6/dia, tendência de alta (1,50x), previsão 7,0/dia. |
| SKU00068 | Produto 68 | 169 | Beta | R$ 5.470,53 | Crítico | 4,5/dia (baixa) | Cobertura de 5.5 dia(s), menor que o lead time do fornecedor (21 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,1/dia, tendência de queda (0,74x), previsão 4,5/dia. |
| SKU00126 | Produto 126 | 171 | Beta | R$ 12.787,38 | Crítico | 3,2/dia (baixa) | Cobertura de 5.5 dia(s), menor que o lead time do fornecedor (23 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,3/dia, tendência de queda (0,50x), previsão 3,2/dia. |
| SKU00006 | Produto 6 | 180 | Alfa | R$ 6.213,60 | Crítico | 6,0/dia (baixa) | Cobertura de 5.7 dia(s), menor que o lead time do fornecedor (17 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,1/dia, tendência de alta (1,17x), previsão 6,0/dia. |
| SKU00430 | Produto 430 | 157 | Beta | R$ 5.129,19 | Crítico | 3,3/dia (baixa) | Cobertura de 5.9 dia(s), menor que o lead time do fornecedor (8 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,6/dia, tendência de queda (0,50x), previsão 3,3/dia. |
| SKU00009 | Produto 9 | 179 | Alfa | R$ 5.910,58 | Crítico | 5,7/dia (baixa) | Cobertura de 6.0 dia(s), menor que o lead time do fornecedor (12 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de queda (0,97x), previsão 5,7/dia. |
| SKU00117 | Produto 117 | 252 | Alfa | R$ 19.315,80 | Crítico | 9,6/dia (baixa) | Cobertura de 6.1 dia(s), menor que o lead time do fornecedor (15 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,9/dia, tendência de alta (1,39x), previsão 9,6/dia. |
| SKU00257 | Produto 257 | 197 | Beta | R$ 7.023,05 | Crítico | 5,3/dia (baixa) | Cobertura de 6.1 dia(s), menor que o lead time do fornecedor (19 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,2/dia, tendência de queda (0,85x), previsão 5,3/dia. |
| SKU00358 | Produto 358 | 153 | Alfa | R$ 4.068,27 | Crítico | 3,9/dia (baixa) | Cobertura de 6.5 dia(s), menor que o lead time do fornecedor (9 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,6/dia, tendência de queda (0,69x), previsão 3,9/dia. |
| SKU00435 | Produto 435 | 209 | Alfa | R$ 11.612,04 | Crítico | 7,5/dia (baixa) | Cobertura de 6.5 dia(s), menor que o lead time do fornecedor (16 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,0/dia, tendência de alta (1,50x), previsão 7,5/dia. |
| SKU00321 | Produto 321 | 173 | Alfa | R$ 7.106,84 | Crítico | 6,5/dia (baixa) | Cobertura de 6.7 dia(s), menor que o lead time do fornecedor (8 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,3/dia, tendência de alta (1,21x), previsão 6,5/dia. |
| SKU00086 | Produto 86 | 146 | Beta | R$ 7.669,38 | Crítico | 4,1/dia (baixa) | Cobertura de 7.2 dia(s), menor que o lead time do fornecedor (9 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,1/dia, tendência de queda (0,67x), previsão 4,1/dia. |
| SKU00479 | Produto 479 | 170 | Beta | R$ 7.257,30 | Crítico | 5,1/dia (baixa) | Cobertura de 7.3 dia(s), menor que o lead time do fornecedor (23 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, tendência de queda (0,89x), previsão 5,1/dia. |
| SKU00156 | Produto 156 | 184 | Beta | R$ 5.323,12 | Crítico | 4,7/dia (baixa) | Cobertura de 7.5 dia(s), menor que o lead time do fornecedor (20 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, tendência de queda (0,82x), previsão 4,7/dia. |
| SKU00407 | Produto 407 | 191 | Beta | R$ 10.075,25 | Crítico | 7,9/dia (baixa) | Cobertura de 7.6 dia(s), menor que o lead time do fornecedor (9 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,3/dia, tendência de alta (1,50x), previsão 7,9/dia. |
| SKU00385 | Produto 385 | 176 | Beta | R$ 9.973,92 | Crítico | 6,2/dia (baixa) | Cobertura de 7.8 dia(s), menor que o lead time do fornecedor (23 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,4/dia, tendência de queda (0,98x), previsão 6,2/dia. |
| SKU00466 | Produto 466 | 213 | Alfa | R$ 15.885,54 | Crítico | 8,3/dia (baixa) | Cobertura de 8.0 dia(s), menor que o lead time do fornecedor (13 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,5/dia, tendência de alta (1,50x), previsão 8,3/dia. |
| SKU00442 | Produto 442 | 170 | Beta | R$ 2.235,50 | Crítico | 6,4/dia (baixa) | Cobertura de 8.0 dia(s), menor que o lead time do fornecedor (13 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,5/dia, tendência de queda (0,97x), previsão 6,4/dia. |
| SKU00312 | Produto 312 | 145 | Alfa | R$ 7.930,05 | Crítico | 4,5/dia (baixa) | Cobertura de 8.5 dia(s), menor que o lead time do fornecedor (12 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,6/dia, tendência de queda (0,80x), previsão 4,5/dia. |
| SKU00195 | Produto 195 | 116 | Beta | R$ 8.471,48 | Crítico | 2,4/dia (baixa) | Cobertura de 8.8 dia(s), menor que o lead time do fornecedor (19 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 4,8/dia, tendência de queda (0,50x), previsão 2,4/dia. |
| SKU00240 | Produto 240 | 158 | Alfa | R$ 10.586,00 | Crítico | 6,3/dia (baixa) | Cobertura de 8.9 dia(s), menor que o lead time do fornecedor (11 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,5/dia, tendência de alta (1,16x), previsão 6,3/dia. |
| SKU00459 | Produto 459 | 122 | Beta | R$ 4.878,78 | Crítico | 2,6/dia (baixa) | Cobertura de 9.3 dia(s), menor que o lead time do fornecedor (12 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,2/dia, tendência de queda (0,50x), previsão 2,6/dia. |
| SKU00411 | Produto 411 | 220 | Beta | R$ 5.638,60 | Crítico | 9,9/dia (baixa) | Cobertura de 9.6 dia(s), menor que o lead time do fornecedor (11 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,6/dia, tendência de alta (1,50x), previsão 9,9/dia. |
| SKU00167 | Produto 167 | 172 | Beta | R$ 11.769,96 | Crítico | 6,8/dia (baixa) | Cobertura de 9.7 dia(s), menor que o lead time do fornecedor (15 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, tendência de alta (1,20x), previsão 6,8/dia. |
| SKU00456 | Produto 456 | 166 | Alfa | R$ 7.436,80 | Crítico | 4,6/dia (baixa) | Cobertura de 9.8 dia(s), menor que o lead time do fornecedor (26 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,1/dia, tendência de queda (0,75x), previsão 4,6/dia. |
| SKU00177 | Produto 177 | 154 | Alfa | R$ 6.888,42 | Crítico | 6,5/dia (baixa) | Cobertura de 9.9 dia(s), menor que o lead time do fornecedor (12 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,0/dia, tendência de alta (1,08x), previsão 6,5/dia. |
| SKU00305 | Produto 305 | 148 | Alfa | R$ 2.825,32 | Crítico | 3,0/dia (baixa) | Cobertura de 10.0 dia(s), menor que o lead time do fornecedor (22 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de queda (0,50x), previsão 3,0/dia. |
| SKU00261 | Produto 261 | 169 | Beta | R$ 2.949,05 | Crítico | 6,8/dia (baixa) | Cobertura de 10.1 dia(s), menor que o lead time do fornecedor (18 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,3/dia, tendência de alta (1,07x), previsão 6,8/dia. |
| SKU00362 | Produto 362 | 190 | Alfa | R$ 11.236,60 | Crítico | 8,2/dia (baixa) | Cobertura de 10.8 dia(s), menor que o lead time do fornecedor (16 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,6/dia, tendência de alta (1,25x), previsão 8,2/dia. |
| SKU00325 | Produto 325 | 188 | Alfa | R$ 7.127,08 | Crítico | 8,2/dia (baixa) | Cobertura de 11.2 dia(s), menor que o lead time do fornecedor (14 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,8/dia, tendência de alta (1,43x), previsão 8,2/dia. |
| SKU00252 | Produto 252 | 150 | Beta | R$ 5.263,50 | Crítico | 3,0/dia (baixa) | Cobertura de 11.5 dia(s), menor que o lead time do fornecedor (16 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,0/dia, tendência de queda (0,50x), previsão 3,0/dia. |
| SKU00101 | Produto 101 | 156 | Alfa | R$ 4.851,60 | Crítico | 2,9/dia (baixa) | Cobertura de 11.6 dia(s), menor que o lead time do fornecedor (15 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,8/dia, tendência de queda (0,50x), previsão 2,9/dia. |
| SKU00258 | Produto 258 | 140 | Beta | R$ 10.494,40 | Crítico | 4,5/dia (baixa) | Cobertura de 11.6 dia(s), menor que o lead time do fornecedor (14 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, tendência de queda (0,79x), previsão 4,5/dia. |
| SKU00397 | Produto 397 | 151 | Alfa | R$ 9.061,51 | Crítico | 6,7/dia (baixa) | Cobertura de 11.7 dia(s), menor que o lead time do fornecedor (14 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,6/dia, tendência de alta (1,19x), previsão 6,7/dia. |
| SKU00425 | Produto 425 | 139 | Alfa | R$ 820,10 | Crítico | 5,0/dia (baixa) | Cobertura de 12.7 dia(s), menor que o lead time do fornecedor (17 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,1/dia, tendência de queda (0,82x), previsão 5,0/dia. |
| SKU00383 | Produto 383 | 163 | Beta | R$ 11.110,08 | Crítico | 3,7/dia (baixa) | Cobertura de 13.1 dia(s), menor que o lead time do fornecedor (23 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 7,4/dia, tendência de queda (0,51x), previsão 3,7/dia. |
| SKU00205 | Produto 205 | 162 | Beta | R$ 12.182,40 | Crítico | 7,9/dia (baixa) | Cobertura de 13.4 dia(s), menor que o lead time do fornecedor (14 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,2/dia, tendência de alta (1,29x), previsão 7,9/dia. |
| SKU00313 | Produto 313 | 174 | Beta | R$ 7.469,82 | Crítico | 9,0/dia (baixa) | Cobertura de 13.5 dia(s), menor que o lead time do fornecedor (20 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,0/dia, tendência de alta (1,50x), previsão 9,0/dia. |
| SKU00485 | Produto 485 | 136 | Beta | R$ 1.279,76 | Crítico | 6,7/dia (baixa) | Cobertura de 14.0 dia(s), menor que o lead time do fornecedor (14 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,4/dia, tendência de alta (1,24x), previsão 6,7/dia. |
| SKU00096 | Produto 96 | 134 | Alfa | R$ 1.768,80 | Crítico | 5,7/dia (baixa) | Cobertura de 15.2 dia(s), menor que o lead time do fornecedor (28 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,3/dia, tendência de queda (0,91x), previsão 5,7/dia. |
| SKU00210 | Produto 210 | 133 | Beta | R$ 3.237,22 | Crítico | 6,7/dia (baixa) | Cobertura de 15.5 dia(s), menor que o lead time do fornecedor (20 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,2/dia, tendência de alta (1,28x), previsão 6,7/dia. |
| SKU00087 | Produto 87 | 156 | Alfa | R$ 8.038,68 | Crítico | 8,0/dia (baixa) | Cobertura de 15.5 dia(s), menor que o lead time do fornecedor (22 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,6/dia, tendência de alta (1,21x), previsão 8,0/dia. |
| SKU00418 | Produto 418 | 147 | Beta | R$ 1.242,15 | Crítico | 6,0/dia (baixa) | Cobertura de 15.8 dia(s), menor que o lead time do fornecedor (23 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de alta (1,02x), previsão 6,0/dia. |
| SKU00022 | Produto 22 | 99 | Alfa | R$ 7.444,80 | Crítico | 2,9/dia (baixa) | Cobertura de 16.0 dia(s), menor que o lead time do fornecedor (19 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,4/dia, tendência de queda (0,54x), previsão 2,9/dia. |
| SKU00398 | Produto 398 | 134 | Beta | R$ 6.968,00 | Crítico | 6,8/dia (baixa) | Cobertura de 16.5 dia(s), menor que o lead time do fornecedor (29 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, tendência de alta (1,18x), previsão 6,8/dia. |
| SKU00341 | Produto 341 | 114 | Beta | R$ 5.453,76 | Crítico | 6,2/dia (baixa) | Cobertura de 18.0 dia(s), menor que o lead time do fornecedor (21 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,0/dia, tendência de alta (1,04x), previsão 6,2/dia. |
| SKU00446 | Produto 446 | 115 | Alfa | R$ 7.326,65 | Crítico | 7,4/dia (baixa) | Cobertura de 18.2 dia(s), menor que o lead time do fornecedor (23 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,0/dia, tendência de alta (1,50x), previsão 7,4/dia. |
| SKU00308 | Produto 308 | 100 | Beta | R$ 881,00 | Crítico | 4,9/dia (baixa) | Cobertura de 20.0 dia(s), menor que o lead time do fornecedor (22 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,7/dia, tendência de queda (0,72x), previsão 4,9/dia. |
| SKU00029 | Produto 29 | 100 | Beta | R$ 7.238,00 | Crítico | 7,9/dia (baixa) | Cobertura de 22.4 dia(s), menor que o lead time do fornecedor (23 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de alta (1,33x), previsão 7,9/dia. |
| SKU00409 | Produto 409 | 239 | Alfa | R$ 4.576,85 | Crítico | 4,5/dia (baixa) | Cobertura de 0.7 dia(s), menor que o lead time do fornecedor (18 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,8/dia, tendência de queda (0,65x), previsão 4,5/dia. |
| SKU00299 | Produto 299 | 233 | Alfa | R$ 10.552,57 | Crítico | 7,3/dia (média) | Cobertura de 1.1 dia(s), menor que o lead time do fornecedor (14 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,4/dia, tendência de alta (1,14x), previsão 7,3/dia. |
| SKU00116 | Produto 116 | 219 | Beta | R$ 2.768,16 | Crítico | 6,6/dia (baixa) | Cobertura de 2.0 dia(s), menor que o lead time do fornecedor (9 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,6/dia, previsão 6,6/dia. |
| SKU00146 | Produto 146 | 153 | Beta | R$ 12.050,28 | Crítico | 4,1/dia (baixa) | Cobertura de 2.7 dia(s), menor que o lead time do fornecedor (11 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de queda (0,71x), previsão 4,1/dia. |
| SKU00055 | Produto 55 | 174 | Beta | R$ 2.620,44 | Crítico | 5,5/dia (baixa) | Cobertura de 2.9 dia(s), menor que o lead time do fornecedor (8 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,3/dia, tendência de alta (1,04x), previsão 5,5/dia. |
| SKU00044 | Produto 44 | 215 | Beta | R$ 13.990,05 | Crítico | 5,7/dia (baixa) | Cobertura de 3.7 dia(s), menor que o lead time do fornecedor (11 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,1/dia, tendência de queda (0,93x), previsão 5,7/dia. |
| SKU00438 | Produto 438 | 171 | Beta | R$ 12.205,98 | Crítico | 2,9/dia (baixa) | Cobertura de 5.3 dia(s), menor que o lead time do fornecedor (9 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,8/dia, tendência de queda (0,50x), previsão 2,9/dia. |
| SKU00364 | Produto 364 | 230 | Alfa | R$ 8.263,90 | Crítico | 8,6/dia (baixa) | Cobertura de 5.4 dia(s), menor que o lead time do fornecedor (10 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, tendência de alta (1,50x), previsão 8,6/dia. |
| SKU00197 | Produto 197 | 239 | Alfa | R$ 3.451,16 | Crítico | 8,8/dia (baixa) | Cobertura de 5.4 dia(s), menor que o lead time do fornecedor (16 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de alta (1,50x), previsão 8,8/dia. |
| SKU00496 | Produto 496 | 225 | Beta | R$ 6.527,25 | Crítico | 8,3/dia (baixa) | Cobertura de 5.7 dia(s), menor que o lead time do fornecedor (17 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,5/dia, tendência de alta (1,50x), previsão 8,3/dia. |
| SKU00032 | Produto 32 | 143 | Beta | R$ 10.755,03 | Crítico | 4,6/dia (baixa) | Cobertura de 6.7 dia(s), menor que o lead time do fornecedor (9 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,4/dia, tendência de queda (0,85x), previsão 4,6/dia. |
| SKU00272 | Produto 272 | 221 | Beta | R$ 14.546,22 | Crítico | 9,1/dia (baixa) | Cobertura de 6.9 dia(s), menor que o lead time do fornecedor (7 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,1/dia, tendência de alta (1,50x), previsão 9,1/dia. |
| SKU00208 | Produto 208 | 153 | Beta | R$ 9.313,11 | Crítico | 6,9/dia (baixa) | Cobertura de 13.9 dia(s), menor que o lead time do fornecedor (28 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,1/dia, tendência de alta (1,14x), previsão 6,9/dia. |
| SKU00412 | Produto 412 | 143 | Alfa | R$ 1.304,16 | Crítico | 7,5/dia (baixa) | Cobertura de 14.7 dia(s), menor que o lead time do fornecedor (22 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,8/dia, tendência de alta (1,29x), previsão 7,5/dia. |
| SKU00494 | Produto 494 | 131 | Alfa | R$ 1.315,24 | Crítico | 7,7/dia (baixa) | Cobertura de 15.4 dia(s), menor que o lead time do fornecedor (16 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,3/dia, tendência de alta (1,46x), previsão 7,7/dia. |
| SKU00188 | Produto 188 | 96 | Alfa | R$ 1.576,32 | Crítico | 4,5/dia (baixa) | Cobertura de 17.6 dia(s), menor que o lead time do fornecedor (24 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,2/dia, tendência de queda (0,86x), previsão 4,5/dia. |
| SKU00223 | Produto 223 | 81 | Alfa | R$ 5.393,79 | Crítico | 2,4/dia (baixa) | Cobertura de 17.6 dia(s), menor que o lead time do fornecedor (22 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 4,8/dia, tendência de queda (0,50x), previsão 2,4/dia. |
| SKU00380 | Produto 380 | 177 | Beta | R$ 12.595,32 | Crítico | 3,8/dia (baixa) | Cobertura de 0.4 dia(s), menor que o lead time do fornecedor (5 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, tendência de queda (0,66x), previsão 3,8/dia. |
| SKU00477 | Produto 477 | 198 | Beta | R$ 4.928,22 | Crítico | 6,1/dia (baixa) | Cobertura de 1.1 dia(s), menor que o lead time do fornecedor (21 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,3/dia, tendência de alta (1,14x), previsão 6,1/dia. |
| SKU00232 | Produto 232 | 150 | Alfa | R$ 3.094,50 | Crítico | 3,0/dia (baixa) | Cobertura de 1.5 dia(s), menor que o lead time do fornecedor (15 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de queda (0,50x), previsão 3,0/dia. |
| SKU00137 | Produto 137 | 229 | Beta | R$ 6.592,91 | Crítico | 7,4/dia (baixa) | Cobertura de 1.6 dia(s), menor que o lead time do fornecedor (12 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,5/dia, tendência de alta (1,35x), previsão 7,4/dia. |
| SKU00035 | Produto 35 | 137 | Beta | R$ 7.735,02 | Crítico | 3,9/dia (baixa) | Cobertura de 5.3 dia(s), menor que o lead time do fornecedor (16 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,3/dia, tendência de queda (0,73x), previsão 3,9/dia. |
| SKU00132 | Produto 132 | 181 | Beta | R$ 13.377,71 | Crítico | 6,6/dia (baixa) | Cobertura de 5.4 dia(s), menor que o lead time do fornecedor (12 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de alta (1,13x), previsão 6,6/dia. |
| SKU00242 | Produto 242 | 161 | Beta | R$ 3.368,12 | Crítico | 5,9/dia (baixa) | Cobertura de 6.3 dia(s), menor que o lead time do fornecedor (14 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,4/dia, tendência de alta (1,08x), previsão 5,9/dia. |
| SKU00170 | Produto 170 | 182 | Alfa | R$ 5.976,88 | Crítico | 6,6/dia (baixa) | Cobertura de 6.3 dia(s), menor que o lead time do fornecedor (23 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 4,9/dia, tendência de alta (1,35x), previsão 6,6/dia. |
| SKU00417 | Produto 417 | 186 | Alfa | R$ 14.227,14 | Crítico | 5,7/dia (baixa) | Cobertura de 6.6 dia(s), menor que o lead time do fornecedor (9 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,3/dia, tendência de queda (0,92x), previsão 5,7/dia. |
| SKU00309 | Produto 309 | 171 | Beta | R$ 6.954,57 | Crítico | 5,5/dia (baixa) | Cobertura de 6.7 dia(s), menor que o lead time do fornecedor (17 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,3/dia, tendência de queda (0,87x), previsão 5,5/dia. |
| SKU00071 | Produto 71 | 218 | Alfa | R$ 4.508,24 | Crítico | 9,2/dia (baixa) | Cobertura de 8.2 dia(s), menor que o lead time do fornecedor (13 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,8/dia, tendência de alta (1,34x), previsão 9,2/dia. |
| SKU00073 | Produto 73 | 152 | Alfa | R$ 12.049,04 | Crítico | 4,6/dia (baixa) | Cobertura de 8.2 dia(s), menor que o lead time do fornecedor (10 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,4/dia, tendência de queda (0,87x), previsão 4,6/dia. |
| SKU00099 | Produto 99 | 142 | Beta | R$ 1.025,24 | Crítico | 4,5/dia (baixa) | Cobertura de 9.1 dia(s), menor que o lead time do fornecedor (11 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,0/dia, tendência de queda (0,74x), previsão 4,5/dia. |
| SKU00328 | Produto 328 | 134 | Alfa | R$ 9.802,10 | Crítico | 2,9/dia (baixa) | Cobertura de 9.9 dia(s), menor que o lead time do fornecedor (16 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de queda (0,50x), previsão 2,9/dia. |
| SKU00255 | Produto 255 | 123 | Alfa | R$ 4.126,65 | Crítico | 4,8/dia (baixa) | Cobertura de 10.5 dia(s), menor que o lead time do fornecedor (12 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,5/dia, tendência de queda (0,87x), previsão 4,8/dia. |
| SKU00468 | Produto 468 | 153 | Alfa | R$ 2.978,91 | Crítico | 5,6/dia (baixa) | Cobertura de 10.5 dia(s), menor que o lead time do fornecedor (13 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 4,4/dia, tendência de alta (1,28x), previsão 5,6/dia. |
| SKU00008 | Produto 8 | 128 | Beta | R$ 4.636,16 | Crítico | 2,9/dia (baixa) | Cobertura de 13.0 dia(s), menor que o lead time do fornecedor (21 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,8/dia, tendência de queda (0,50x), previsão 2,9/dia. |
| SKU00168 | Produto 168 | 152 | Beta | R$ 3.646,48 | Crítico | 8,8/dia (baixa) | Cobertura de 15.1 dia(s), menor que o lead time do fornecedor (18 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,0/dia, tendência de alta (1,47x), previsão 8,8/dia. |
| SKU00220 | Produto 220 | 212 | Alfa | R$ 9.270,76 | Atenção | 8,2/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 6.2 dias); ainda há tempo dentro do lead time de 5 dias, mas é hora de comprar. demanda base 5,9/dia, tendência de alta (1,38x), previsão 8,2/dia. |
| SKU00119 | Produto 119 | 191 | Alfa | R$ 1.892,81 | Atenção | 6,0/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 6.2 dias); ainda há tempo dentro do lead time de 6 dias, mas é hora de comprar. demanda base 5,9/dia, tendência de alta (1,03x), previsão 6,0/dia. |
| SKU00375 | Produto 375 | 153 | Alfa | R$ 3.078,36 | Atenção | 4,8/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 6.5 dias); ainda há tempo dentro do lead time de 6 dias, mas é hora de comprar. demanda base 5,8/dia, tendência de queda (0,84x), previsão 4,8/dia. |
| SKU00391 | Produto 391 | 263 | Beta | R$ 10.635,72 | Atenção | 8,7/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 6.8 dias); ainda há tempo dentro do lead time de 5 dias, mas é hora de comprar. demanda base 5,8/dia, tendência de alta (1,50x), previsão 8,7/dia. |
| SKU00181 | Produto 181 | 194 | Beta | R$ 6.795,82 | Atenção | 7,8/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 7.7 dias); ainda há tempo dentro do lead time de 6 dias, mas é hora de comprar. demanda base 6,2/dia, tendência de alta (1,25x), previsão 7,8/dia. |
| SKU00356 | Produto 356 | 176 | Beta | R$ 6.703,84 | Atenção | 6,8/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 8.4 dias); ainda há tempo dentro do lead time de 7 dias, mas é hora de comprar. demanda base 6,2/dia, tendência de alta (1,10x), previsão 6,8/dia. |
| SKU00433 | Produto 433 | 131 | Alfa | R$ 3.030,03 | Atenção | 3,9/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 9.8 dias); ainda há tempo dentro do lead time de 9 dias, mas é hora de comprar. demanda base 5,4/dia, tendência de queda (0,72x), previsão 3,9/dia. |
| SKU00186 | Produto 186 | 155 | Alfa | R$ 5.866,75 | Atenção | 7,7/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 10.3 dias); ainda há tempo dentro do lead time de 10 dias, mas é hora de comprar. demanda base 5,9/dia, tendência de alta (1,32x), previsão 7,7/dia. |
| SKU00349 | Produto 349 | 142 | Alfa | R$ 9.187,40 | Atenção | 5,2/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 10.7 dias); ainda há tempo dentro do lead time de 10 dias, mas é hora de comprar. demanda base 5,9/dia, tendência de queda (0,88x), previsão 5,2/dia. |
| SKU00082 | Produto 82 | 131 | Alfa | R$ 4.000,74 | Atenção | 5,5/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 11.2 dias); ainda há tempo dentro do lead time de 8 dias, mas é hora de comprar. demanda base 6,1/dia, tendência de queda (0,89x), previsão 5,5/dia. |
| SKU00229 | Produto 229 | 129 | Alfa | R$ 5.859,18 | Atenção | 4,6/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 12.1 dias); ainda há tempo dentro do lead time de 11 dias, mas é hora de comprar. demanda base 5,6/dia, tendência de queda (0,81x), previsão 4,6/dia. |
| SKU00198 | Produto 198 | 224 | Beta | R$ 6.605,76 | Atenção | 9,9/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 12.3 dias); ainda há tempo dentro do lead time de 12 dias, mas é hora de comprar. demanda base 6,6/dia, tendência de alta (1,50x), previsão 9,9/dia. |
| SKU00338 | Produto 338 | 132 | Alfa | R$ 8.723,88 | Atenção | 6,1/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 13.3 dias); ainda há tempo dentro do lead time de 12 dias, mas é hora de comprar. demanda base 5,8/dia, tendência de alta (1,05x), previsão 6,1/dia. |
| SKU00051 | Produto 51 | 109 | Alfa | R$ 2.044,84 | Atenção | 3,3/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 14.6 dias); ainda há tempo dentro do lead time de 14 dias, mas é hora de comprar. demanda base 5,1/dia, tendência de queda (0,64x), previsão 3,3/dia. |
| SKU00110 | Produto 110 | 121 | Beta | R$ 3.557,40 | Atenção | 6,8/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 16.3 dias); ainda há tempo dentro do lead time de 14 dias, mas é hora de comprar. demanda base 4,5/dia, tendência de alta (1,50x), previsão 6,8/dia. |
| SKU00153 | Produto 153 | 125 | Beta | R$ 9.100,00 | Atenção | 6,5/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 16.6 dias); ainda há tempo dentro do lead time de 16 dias, mas é hora de comprar. demanda base 5,9/dia, tendência de alta (1,10x), previsão 6,5/dia. |
| SKU00345 | Produto 345 | 107 | Alfa | R$ 7.451,48 | Atenção | 5,4/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 16.9 dias); ainda há tempo dentro do lead time de 15 dias, mas é hora de comprar. demanda base 5,1/dia, tendência de alta (1,06x), previsão 5,4/dia. |
| SKU00449 | Produto 449 | 105 | Alfa | R$ 4.832,10 | Atenção | 6,0/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 17.7 dias); ainda há tempo dentro do lead time de 14 dias, mas é hora de comprar. demanda base 5,4/dia, tendência de alta (1,12x), previsão 6,0/dia. |
| SKU00215 | Produto 215 | 92 | Beta | R$ 6.897,24 | Atenção | 5,7/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 18.9 dias); ainda há tempo dentro do lead time de 15 dias, mas é hora de comprar. demanda base 5,1/dia, tendência de alta (1,13x), previsão 5,7/dia. |
| SKU00370 | Produto 370 | 109 | Alfa | R$ 961,38 | Atenção | 7,1/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 19.0 dias); ainda há tempo dentro do lead time de 15 dias, mas é hora de comprar. demanda base 5,8/dia, tendência de alta (1,23x), previsão 7,1/dia. |
| SKU00348 | Produto 348 | 69 | Alfa | R$ 1.382,76 | Atenção | 2,7/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 19.3 dias); ainda há tempo dentro do lead time de 15 dias, mas é hora de comprar. demanda base 5,3/dia, tendência de queda (0,50x), previsão 2,7/dia. |
| SKU00052 | Produto 52 | 97 | Alfa | R$ 5.114,81 | Atenção | 6,9/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 21.1 dias); ainda há tempo dentro do lead time de 18 dias, mas é hora de comprar. demanda base 6,1/dia, tendência de alta (1,12x), previsão 6,9/dia. |
| SKU00300 | Produto 300 | 92 | Alfa | R$ 4.722,36 | Atenção | 6,8/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 21.2 dias); ainda há tempo dentro do lead time de 17 dias, mas é hora de comprar. demanda base 6,1/dia, tendência de alta (1,13x), previsão 6,8/dia. |
| SKU00187 | Produto 187 | 92 | Alfa | R$ 2.398,44 | Atenção | 7,0/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 21.7 dias); ainda há tempo dentro do lead time de 18 dias, mas é hora de comprar. demanda base 6,2/dia, tendência de alta (1,13x), previsão 7,0/dia. |
| SKU00021 | Produto 21 | 69 | Beta | R$ 4.100,67 | Atenção | 3,8/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 24.4 dias); ainda há tempo dentro do lead time de 20 dias, mas é hora de comprar. demanda base 6,7/dia, tendência de queda (0,57x), previsão 3,8/dia. |
| SKU00392 | Produto 392 | 71 | Beta | R$ 2.974,19 | Atenção | 6,0/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 24.5 dias); ainda há tempo dentro do lead time de 23 dias, mas é hora de comprar. demanda base 5,5/dia, tendência de alta (1,09x), previsão 6,0/dia. |
| SKU00329 | Produto 329 | 80 | Alfa | R$ 495,20 | Atenção | 8,8/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 25.2 dias); ainda há tempo dentro do lead time de 24 dias, mas é hora de comprar. demanda base 6,6/dia, tendência de alta (1,33x), previsão 8,8/dia. |
| SKU00287 | Produto 287 | 85 | Beta | R$ 827,05 | Atenção | 9,0/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 25.3 dias); ainda há tempo dentro do lead time de 24 dias, mas é hora de comprar. demanda base 6,8/dia, tendência de alta (1,32x), previsão 9,0/dia. |
| SKU00067 | Produto 67 | 55 | Beta | R$ 1.810,60 | Atenção | 4,7/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 26.3 dias); ainda há tempo dentro do lead time de 22 dias, mas é hora de comprar. demanda base 5,8/dia, tendência de queda (0,81x), previsão 4,7/dia. |
| SKU00276 | Produto 276 | 59 | Alfa | R$ 401,20 | Atenção | 6,9/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 26.5 dias); ainda há tempo dentro do lead time de 23 dias, mas é hora de comprar. demanda base 5,6/dia, tendência de alta (1,24x), previsão 6,9/dia. |
| SKU00200 | Produto 200 | 61 | Beta | R$ 939,40 | Atenção | 3,3/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 26.5 dias); ainda há tempo dentro do lead time de 26 dias, mas é hora de comprar. demanda base 6,5/dia, tendência de queda (0,50x), previsão 3,3/dia. |
| SKU00019 | Produto 19 | 56 | Beta | R$ 1.490,16 | Atenção | 6,7/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 26.8 dias); ainda há tempo dentro do lead time de 24 dias, mas é hora de comprar. demanda base 5,3/dia, tendência de alta (1,26x), previsão 6,7/dia. |
| SKU00228 | Produto 228 | 56 | Alfa | R$ 985,60 | Atenção | 7,9/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 27.7 dias); ainda há tempo dentro do lead time de 23 dias, mas é hora de comprar. demanda base 6,8/dia, tendência de alta (1,16x), previsão 7,9/dia. |
| SKU00179 | Produto 179 | 55 | Alfa | R$ 949,85 | Atenção | 7,1/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 28.0 dias); ainda há tempo dentro do lead time de 25 dias, mas é hora de comprar. demanda base 5,2/dia, tendência de alta (1,36x), previsão 7,1/dia. |
| SKU00120 | Produto 120 | 43 | Alfa | R$ 379,26 | Atenção | 3,7/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 29.2 dias); ainda há tempo dentro do lead time de 24 dias, mas é hora de comprar. demanda base 6,1/dia, tendência de queda (0,62x), previsão 3,7/dia. |
| SKU00265 | Produto 265 | 48 | Beta | R$ 256,80 | Atenção | 6,5/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 29.7 dias); ainda há tempo dentro do lead time de 28 dias, mas é hora de comprar. demanda base 6,9/dia, tendência de queda (0,93x), previsão 6,5/dia. |
| SKU00234 | Produto 234 | 41 | Beta | R$ 2.214,82 | Atenção | 5,6/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 30.2 dias); ainda há tempo dentro do lead time de 26 dias, mas é hora de comprar. demanda base 6,0/dia, tendência de queda (0,93x), previsão 5,6/dia. |
| SKU00108 | Produto 108 | 32 | Beta | R$ 984,00 | Atenção | 5,4/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 31.9 dias); ainda há tempo dentro do lead time de 29 dias, mas é hora de comprar. demanda base 5,8/dia, tendência de queda (0,93x), previsão 5,4/dia. |
| SKU00448 | Produto 448 | 49 | Beta | R$ 400,82 | Atenção | 6,0/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 34.4 dias); ainda há tempo dentro do lead time de 29 dias, mas é hora de comprar. demanda base 6,5/dia, tendência de queda (0,92x), previsão 6,0/dia. |
| SKU00393 | Produto 393 | 37 | Beta | R$ 384,43 | Atenção | 6,9/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 34.7 dias); ainda há tempo dentro do lead time de 29 dias, mas é hora de comprar. demanda base 6,3/dia, tendência de alta (1,09x), previsão 6,9/dia. |
| SKU00413 | Produto 413 | 229 | Alfa | R$ 3.812,85 | Atenção | 9,3/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 5.9 dias); ainda há tempo dentro do lead time de 5 dias, mas é hora de comprar. demanda base 6,4/dia, tendência de alta (1,46x), previsão 9,3/dia. |
| SKU00461 | Produto 461 | 211 | Alfa | R$ 6.477,70 | Atenção | 8,4/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 6.7 dias); ainda há tempo dentro do lead time de 6 dias, mas é hora de comprar. demanda base 6,8/dia, tendência de alta (1,23x), previsão 8,4/dia. |
| SKU00038 | Produto 38 | 128 | Beta | R$ 9.080,32 | Atenção | 5,6/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 15.1 dias); ainda há tempo dentro do lead time de 14 dias, mas é hora de comprar. demanda base 5,9/dia, tendência de queda (0,96x), previsão 5,6/dia. |
| SKU00497 | Produto 497 | 145 | Beta | R$ 1.384,75 | Atenção | 8,9/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 16.7 dias); ainda há tempo dentro do lead time de 16 dias, mas é hora de comprar. demanda base 5,9/dia, tendência de alta (1,50x), previsão 8,9/dia. |
| SKU00166 | Produto 166 | 91 | Beta | R$ 1.395,03 | Atenção | 5,1/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 20.0 dias); ainda há tempo dentro do lead time de 19 dias, mas é hora de comprar. demanda base 6,4/dia, tendência de queda (0,80x), previsão 5,1/dia. |
| SKU00434 | Produto 434 | 65 | Beta | R$ 1.058,85 | Atenção | 6,9/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 24.9 dias); ainda há tempo dentro do lead time de 21 dias, mas é hora de comprar. demanda base 6,8/dia, tendência de alta (1,02x), previsão 6,9/dia. |
| SKU00072 | Produto 72 | 49 | Beta | R$ 2.288,30 | Atenção | 4,3/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 32.3 dias); ainda há tempo dentro do lead time de 28 dias, mas é hora de comprar. demanda base 5,6/dia, tendência de queda (0,76x), previsão 4,3/dia. |
| SKU00480 | Produto 480 | 147 | Beta | R$ 2.409,33 | Atenção | 8,3/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 14.1 dias); ainda há tempo dentro do lead time de 14 dias, mas é hora de comprar. demanda base 5,5/dia, tendência de alta (1,50x), previsão 8,3/dia. |
| SKU00238 | Produto 238 | 154 | Alfa | R$ 8.976,66 | Atenção | 8,6/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 14.3 dias); ainda há tempo dentro do lead time de 14 dias, mas é hora de comprar. demanda base 5,7/dia, tendência de alta (1,50x), previsão 8,6/dia. |
| SKU00262 | Produto 262 | 79 | Alfa | R$ 2.700,22 | Atenção | 5,9/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 20.0 dias); ainda há tempo dentro do lead time de 17 dias, mas é hora de comprar. demanda base 6,1/dia, tendência de queda (0,98x), previsão 5,9/dia. |
| SKU00139 | Produto 139 | 88 | Alfa | R$ 1.581,36 | Atenção | 8,0/dia (baixa) | Estoque já atingiu o ponto de pedido (cobertura de 21.8 dias); ainda há tempo dentro do lead time de 21 dias, mas é hora de comprar. demanda base 5,9/dia, tendência de alta (1,35x), previsão 8,0/dia. |

## Previsão de Demanda — Atenção

_SKUs cuja previsão de demanda tem confiança baixa — a quantidade sugerida para eles merece uma revisão manual antes de confirmar a compra._

| SKU | Produto | Motivo |
|---|---|---|
| SKU00464 | Produto 464 | efeito do dia da semana (1.41) não aplicado: a compra cobre semanas inteiras |
| SKU00103 | Produto 103 | efeito do dia da semana (1.24) não aplicado: a compra cobre semanas inteiras |
| SKU00302 | Produto 302 | efeito do dia da semana (1.27) não aplicado: a compra cobre semanas inteiras |
| SKU00414 | Produto 414 | efeito do dia da semana (0.61) não aplicado: a compra cobre semanas inteiras |
| SKU00368 | Produto 368 | efeito do dia da semana (1.12) não aplicado: a compra cobre semanas inteiras |
| SKU00453 | Produto 453 | efeito do dia da semana (1.16) não aplicado: a compra cobre semanas inteiras |
| SKU00271 | Produto 271 | efeito do dia da semana (1.17) não aplicado: a compra cobre semanas inteiras |
| SKU00384 | Produto 384 | efeito do dia da semana (0.76) não aplicado: a compra cobre semanas inteiras |
| SKU00169 | Produto 169 | efeito do dia da semana (1.01) não aplicado: a compra cobre semanas inteiras |
| SKU00396 | Produto 396 | efeito do dia da semana (0.89) não aplicado: a compra cobre semanas inteiras |
| SKU00428 | Produto 428 | efeito do dia da semana (1.35) não aplicado: a compra cobre semanas inteiras |
| SKU00327 | Produto 327 | efeito do dia da semana (0.97) não aplicado: a compra cobre semanas inteiras |
| SKU00249 | Produto 249 | efeito do dia da semana (1.12) não aplicado: a compra cobre semanas inteiras |
| SKU00149 | Produto 149 | efeito do dia da semana (0.99) não aplicado: a compra cobre semanas inteiras |
| SKU00351 | Produto 351 | efeito do dia da semana (0.97) não aplicado: a compra cobre semanas inteiras |
| SKU00386 | Produto 386 | efeito do dia da semana (0.73) não aplicado: a compra cobre semanas inteiras |
| SKU00216 | Produto 216 | efeito do dia da semana (1.22) não aplicado: a compra cobre semanas inteiras |
| SKU00279 | Produto 279 | efeito do dia da semana (1.16) não aplicado: a compra cobre semanas inteiras |
| SKU00278 | Produto 278 | efeito do dia da semana (1.26) não aplicado: a compra cobre semanas inteiras |
| SKU00000 | Produto 0 | efeito do dia da semana (1.29) não aplicado: a compra cobre semanas inteiras |
| SKU00245 | Produto 245 | efeito do dia da semana (0.80) não aplicado: a compra cobre semanas inteiras |
| SKU00017 | Produto 17 | efeito do dia da semana (1.04) não aplicado: a compra cobre semanas inteiras; previsão de 10.41/dia limitada a 10.12/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00217 | Produto 217 | efeito do dia da semana (1.09) não aplicado: a compra cobre semanas inteiras |
| SKU00068 | Produto 68 | efeito do dia da semana (1.29) não aplicado: a compra cobre semanas inteiras |
| SKU00126 | Produto 126 | efeito do dia da semana (1.24) não aplicado: a compra cobre semanas inteiras |
| SKU00006 | Produto 6 | efeito do dia da semana (1.14) não aplicado: a compra cobre semanas inteiras |
| SKU00430 | Produto 430 | efeito do dia da semana (1.31) não aplicado: a compra cobre semanas inteiras |
| SKU00009 | Produto 9 | efeito do dia da semana (1.00) não aplicado: a compra cobre semanas inteiras |
| SKU00117 | Produto 117 | efeito do dia da semana (1.08) não aplicado: a compra cobre semanas inteiras; previsão de 9.61/dia limitada a 9.08/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00257 | Produto 257 | efeito do dia da semana (0.86) não aplicado: a compra cobre semanas inteiras |
| SKU00358 | Produto 358 | efeito do dia da semana (1.17) não aplicado: a compra cobre semanas inteiras |
| SKU00435 | Produto 435 | efeito do dia da semana (1.21) não aplicado: a compra cobre semanas inteiras |
| SKU00321 | Produto 321 | efeito do dia da semana (0.88) não aplicado: a compra cobre semanas inteiras |
| SKU00086 | Produto 86 | efeito do dia da semana (0.93) não aplicado: a compra cobre semanas inteiras |
| SKU00479 | Produto 479 | efeito do dia da semana (0.92) não aplicado: a compra cobre semanas inteiras |
| SKU00156 | Produto 156 | efeito do dia da semana (0.75) não aplicado: a compra cobre semanas inteiras |
| SKU00407 | Produto 407 | efeito do dia da semana (0.73) não aplicado: a compra cobre semanas inteiras; previsão de 7.94/dia limitada a 7.46/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00385 | Produto 385 | efeito do dia da semana (0.82) não aplicado: a compra cobre semanas inteiras |
| SKU00466 | Produto 466 | efeito do dia da semana (1.44) não aplicado: a compra cobre semanas inteiras |
| SKU00442 | Produto 442 | efeito do dia da semana (1.11) não aplicado: a compra cobre semanas inteiras |
| SKU00312 | Produto 312 | efeito do dia da semana (1.08) não aplicado: a compra cobre semanas inteiras |
| SKU00195 | Produto 195 | efeito do dia da semana (1.45) não aplicado: a compra cobre semanas inteiras |
| SKU00240 | Produto 240 | efeito do dia da semana (0.66) não aplicado: a compra cobre semanas inteiras |
| SKU00459 | Produto 459 | efeito do dia da semana (0.79) não aplicado: a compra cobre semanas inteiras |
| SKU00411 | Produto 411 | efeito do dia da semana (0.87) não aplicado: a compra cobre semanas inteiras; previsão de 9.86/dia limitada a 9.50/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00167 | Produto 167 | efeito do dia da semana (0.96) não aplicado: a compra cobre semanas inteiras |
| SKU00456 | Produto 456 | efeito do dia da semana (1.09) não aplicado: a compra cobre semanas inteiras |
| SKU00177 | Produto 177 | efeito do dia da semana (1.01) não aplicado: a compra cobre semanas inteiras |
| SKU00305 | Produto 305 | efeito do dia da semana (1.07) não aplicado: a compra cobre semanas inteiras |
| SKU00261 | Produto 261 | efeito do dia da semana (0.73) não aplicado: a compra cobre semanas inteiras |
| SKU00362 | Produto 362 | efeito do dia da semana (0.98) não aplicado: a compra cobre semanas inteiras |
| SKU00325 | Produto 325 | efeito do dia da semana (1.06) não aplicado: a compra cobre semanas inteiras |
| SKU00252 | Produto 252 | efeito do dia da semana (0.75) não aplicado: a compra cobre semanas inteiras |
| SKU00101 | Produto 101 | efeito do dia da semana (0.93) não aplicado: a compra cobre semanas inteiras |
| SKU00258 | Produto 258 | efeito do dia da semana (0.90) não aplicado: a compra cobre semanas inteiras |
| SKU00397 | Produto 397 | efeito do dia da semana (0.97) não aplicado: a compra cobre semanas inteiras |
| SKU00425 | Produto 425 | efeito do dia da semana (0.82) não aplicado: a compra cobre semanas inteiras |
| SKU00383 | Produto 383 | efeito do dia da semana (1.00) não aplicado: a compra cobre semanas inteiras |
| SKU00205 | Produto 205 | efeito do dia da semana (0.63) não aplicado: a compra cobre semanas inteiras |
| SKU00313 | Produto 313 | efeito do dia da semana (0.89) não aplicado: a compra cobre semanas inteiras; previsão de 9.02/dia limitada a 8.29/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00485 | Produto 485 | efeito do dia da semana (1.17) não aplicado: a compra cobre semanas inteiras |
| SKU00096 | Produto 96 | efeito do dia da semana (0.65) não aplicado: a compra cobre semanas inteiras |
| SKU00210 | Produto 210 | efeito do dia da semana (1.11) não aplicado: a compra cobre semanas inteiras |
| SKU00087 | Produto 87 | efeito do dia da semana (0.98) não aplicado: a compra cobre semanas inteiras |
| SKU00418 | Produto 418 | efeito do dia da semana (0.92) não aplicado: a compra cobre semanas inteiras |
| SKU00022 | Produto 22 | efeito do dia da semana (1.16) não aplicado: a compra cobre semanas inteiras |
| SKU00398 | Produto 398 | efeito do dia da semana (1.31) não aplicado: a compra cobre semanas inteiras |
| SKU00341 | Produto 341 | efeito do dia da semana (0.79) não aplicado: a compra cobre semanas inteiras |
| SKU00446 | Produto 446 | efeito do dia da semana (0.92) não aplicado: a compra cobre semanas inteiras; previsão de 7.45/dia limitada a 6.88/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00308 | Produto 308 | efeito do dia da semana (0.96) não aplicado: a compra cobre semanas inteiras |
| SKU00029 | Produto 29 | efeito do dia da semana (0.95) não aplicado: a compra cobre semanas inteiras |
| SKU00409 | Produto 409 | efeito do dia da semana (0.74) não aplicado: a compra cobre semanas inteiras |
| SKU00116 | Produto 116 | efeito do dia da semana (0.75) não aplicado: a compra cobre semanas inteiras |
| SKU00146 | Produto 146 | efeito do dia da semana (0.72) não aplicado: a compra cobre semanas inteiras |
| SKU00055 | Produto 55 | efeito do dia da semana (1.20) não aplicado: a compra cobre semanas inteiras |
| SKU00044 | Produto 44 | efeito do dia da semana (1.01) não aplicado: a compra cobre semanas inteiras |
| SKU00438 | Produto 438 | efeito do dia da semana (0.77) não aplicado: a compra cobre semanas inteiras |
| SKU00364 | Produto 364 | efeito do dia da semana (1.08) não aplicado: a compra cobre semanas inteiras |
| SKU00197 | Produto 197 | efeito do dia da semana (0.86) não aplicado: a compra cobre semanas inteiras; previsão de 8.82/dia limitada a 8.67/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00496 | Produto 496 | efeito do dia da semana (0.99) não aplicado: a compra cobre semanas inteiras; previsão de 8.30/dia limitada a 8.25/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00032 | Produto 32 | efeito do dia da semana (1.02) não aplicado: a compra cobre semanas inteiras |
| SKU00272 | Produto 272 | efeito do dia da semana (1.28) não aplicado: a compra cobre semanas inteiras; previsão de 9.11/dia limitada a 8.75/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00208 | Produto 208 | efeito do dia da semana (1.04) não aplicado: a compra cobre semanas inteiras |
| SKU00412 | Produto 412 | efeito do dia da semana (0.82) não aplicado: a compra cobre semanas inteiras |
| SKU00494 | Produto 494 | efeito do dia da semana (0.95) não aplicado: a compra cobre semanas inteiras; previsão de 7.72/dia limitada a 7.46/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00188 | Produto 188 | efeito do dia da semana (1.12) não aplicado: a compra cobre semanas inteiras |
| SKU00223 | Produto 223 | efeito do dia da semana (0.94) não aplicado: a compra cobre semanas inteiras |
| SKU00380 | Produto 380 | efeito do dia da semana (0.78) não aplicado: a compra cobre semanas inteiras |
| SKU00477 | Produto 477 | efeito do dia da semana (0.75) não aplicado: a compra cobre semanas inteiras |
| SKU00232 | Produto 232 | efeito do dia da semana (0.88) não aplicado: a compra cobre semanas inteiras |
| SKU00137 | Produto 137 | efeito do dia da semana (1.19) não aplicado: a compra cobre semanas inteiras |
| SKU00035 | Produto 35 | efeito do dia da semana (0.84) não aplicado: a compra cobre semanas inteiras |
| SKU00132 | Produto 132 | efeito do dia da semana (0.73) não aplicado: a compra cobre semanas inteiras |
| SKU00242 | Produto 242 | efeito do dia da semana (0.81) não aplicado: a compra cobre semanas inteiras |
| SKU00170 | Produto 170 | efeito do dia da semana (0.92) não aplicado: a compra cobre semanas inteiras |
| SKU00417 | Produto 417 | efeito do dia da semana (0.88) não aplicado: a compra cobre semanas inteiras |
| SKU00309 | Produto 309 | efeito do dia da semana (0.64) não aplicado: a compra cobre semanas inteiras |
| SKU00071 | Produto 71 | efeito do dia da semana (0.92) não aplicado: a compra cobre semanas inteiras |
| SKU00073 | Produto 73 | efeito do dia da semana (1.11) não aplicado: a compra cobre semanas inteiras |
| SKU00099 | Produto 99 | efeito do dia da semana (1.05) não aplicado: a compra cobre semanas inteiras |
| SKU00328 | Produto 328 | efeito do dia da semana (1.19) não aplicado: a compra cobre semanas inteiras |
| SKU00255 | Produto 255 | efeito do dia da semana (1.06) não aplicado: a compra cobre semanas inteiras |
| SKU00468 | Produto 468 | efeito do dia da semana (1.19) não aplicado: a compra cobre semanas inteiras |
| SKU00008 | Produto 8 | efeito do dia da semana (1.57) não aplicado: a compra cobre semanas inteiras |
| SKU00168 | Produto 168 | efeito do dia da semana (0.81) não aplicado: a compra cobre semanas inteiras |
| SKU00220 | Produto 220 | efeito do dia da semana (1.11) não aplicado: a compra cobre semanas inteiras; previsão de 8.19/dia limitada a 8.17/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00119 | Produto 119 | efeito do dia da semana (1.03) não aplicado: a compra cobre semanas inteiras |
| SKU00375 | Produto 375 | efeito do dia da semana (0.74) não aplicado: a compra cobre semanas inteiras |
| SKU00391 | Produto 391 | efeito do dia da semana (1.11) não aplicado: a compra cobre semanas inteiras |
| SKU00181 | Produto 181 | efeito do dia da semana (0.93) não aplicado: a compra cobre semanas inteiras |
| SKU00356 | Produto 356 | efeito do dia da semana (0.90) não aplicado: a compra cobre semanas inteiras |
| SKU00433 | Produto 433 | efeito do dia da semana (1.00) não aplicado: a compra cobre semanas inteiras |
| SKU00186 | Produto 186 | efeito do dia da semana (1.10) não aplicado: a compra cobre semanas inteiras; previsão de 7.71/dia limitada a 6.42/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00349 | Produto 349 | efeito do dia da semana (0.97) não aplicado: a compra cobre semanas inteiras |
| SKU00082 | Produto 82 | efeito do dia da semana (1.08) não aplicado: a compra cobre semanas inteiras |
| SKU00229 | Produto 229 | efeito do dia da semana (1.37) não aplicado: a compra cobre semanas inteiras |
| SKU00198 | Produto 198 | efeito do dia da semana (1.58) não aplicado: a compra cobre semanas inteiras |
| SKU00338 | Produto 338 | efeito do dia da semana (0.88) não aplicado: a compra cobre semanas inteiras |
| SKU00051 | Produto 51 | efeito do dia da semana (1.05) não aplicado: a compra cobre semanas inteiras |
| SKU00110 | Produto 110 | efeito do dia da semana (1.47) não aplicado: a compra cobre semanas inteiras |
| SKU00153 | Produto 153 | efeito do dia da semana (1.10) não aplicado: a compra cobre semanas inteiras |
| SKU00345 | Produto 345 | efeito do dia da semana (0.98) não aplicado: a compra cobre semanas inteiras |
| SKU00449 | Produto 449 | efeito do dia da semana (0.68) não aplicado: a compra cobre semanas inteiras |
| SKU00215 | Produto 215 | efeito do dia da semana (0.66) não aplicado: a compra cobre semanas inteiras |
| SKU00370 | Produto 370 | efeito do dia da semana (1.19) não aplicado: a compra cobre semanas inteiras |
| SKU00348 | Produto 348 | efeito do dia da semana (0.94) não aplicado: a compra cobre semanas inteiras |
| SKU00052 | Produto 52 | efeito do dia da semana (1.14) não aplicado: a compra cobre semanas inteiras |
| SKU00300 | Produto 300 | efeito do dia da semana (0.86) não aplicado: a compra cobre semanas inteiras |
| SKU00187 | Produto 187 | efeito do dia da semana (0.98) não aplicado: a compra cobre semanas inteiras |
| SKU00021 | Produto 21 | efeito do dia da semana (1.18) não aplicado: a compra cobre semanas inteiras |
| SKU00392 | Produto 392 | efeito do dia da semana (1.46) não aplicado: a compra cobre semanas inteiras |
| SKU00329 | Produto 329 | efeito do dia da semana (1.20) não aplicado: a compra cobre semanas inteiras |
| SKU00287 | Produto 287 | efeito do dia da semana (1.29) não aplicado: a compra cobre semanas inteiras |
| SKU00067 | Produto 67 | efeito do dia da semana (0.97) não aplicado: a compra cobre semanas inteiras |
| SKU00276 | Produto 276 | efeito do dia da semana (0.85) não aplicado: a compra cobre semanas inteiras |
| SKU00200 | Produto 200 | efeito do dia da semana (0.91) não aplicado: a compra cobre semanas inteiras |
| SKU00019 | Produto 19 | efeito do dia da semana (1.00) não aplicado: a compra cobre semanas inteiras |
| SKU00228 | Produto 228 | efeito do dia da semana (0.83) não aplicado: a compra cobre semanas inteiras |
| SKU00179 | Produto 179 | efeito do dia da semana (1.26) não aplicado: a compra cobre semanas inteiras |
| SKU00120 | Produto 120 | efeito do dia da semana (1.11) não aplicado: a compra cobre semanas inteiras |
| SKU00265 | Produto 265 | efeito do dia da semana (0.69) não aplicado: a compra cobre semanas inteiras |
| SKU00234 | Produto 234 | efeito do dia da semana (1.02) não aplicado: a compra cobre semanas inteiras |
| SKU00108 | Produto 108 | efeito do dia da semana (0.85) não aplicado: a compra cobre semanas inteiras |
| SKU00448 | Produto 448 | efeito do dia da semana (0.84) não aplicado: a compra cobre semanas inteiras |
| SKU00393 | Produto 393 | efeito do dia da semana (1.11) não aplicado: a compra cobre semanas inteiras |
| SKU00413 | Produto 413 | efeito do dia da semana (0.86) não aplicado: a compra cobre semanas inteiras; previsão de 9.27/dia limitada a 8.83/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00461 | Produto 461 | efeito do dia da semana (1.25) não aplicado: a compra cobre semanas inteiras |
| SKU00038 | Produto 38 | efeito do dia da semana (1.28) não aplicado: a compra cobre semanas inteiras |
| SKU00497 | Produto 497 | efeito do dia da semana (0.45) não aplicado: a compra cobre semanas inteiras |
| SKU00166 | Produto 166 | efeito do dia da semana (0.86) não aplicado: a compra cobre semanas inteiras |
| SKU00434 | Produto 434 | efeito do dia da semana (1.09) não aplicado: a compra cobre semanas inteiras |
| SKU00072 | Produto 72 | efeito do dia da semana (0.82) não aplicado: a compra cobre semanas inteiras |
| SKU00480 | Produto 480 | efeito do dia da semana (1.23) não aplicado: a compra cobre semanas inteiras; previsão de 8.27/dia limitada a 8.17/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00238 | Produto 238 | efeito do dia da semana (0.64) não aplicado: a compra cobre semanas inteiras |
| SKU00262 | Produto 262 | efeito do dia da semana (1.07) não aplicado: a compra cobre semanas inteiras |
| SKU00139 | Produto 139 | efeito do dia da semana (0.82) não aplicado: a compra cobre semanas inteiras |
| SKU00286 | Produto 286 | efeito do dia da semana (1.31) não aplicado: a compra cobre semanas inteiras |
| SKU00410 | Produto 410 | efeito do dia da semana (0.90) não aplicado: a compra cobre semanas inteiras |
| SKU00040 | Produto 40 | efeito do dia da semana (0.81) não aplicado: a compra cobre semanas inteiras |
| SKU00482 | Produto 482 | efeito do dia da semana (0.73) não aplicado: a compra cobre semanas inteiras |
| SKU00439 | Produto 439 | efeito do dia da semana (0.82) não aplicado: a compra cobre semanas inteiras |
| SKU00280 | Produto 280 | efeito do dia da semana (0.76) não aplicado: a compra cobre semanas inteiras |
| SKU00193 | Produto 193 | efeito do dia da semana (0.90) não aplicado: a compra cobre semanas inteiras |
| SKU00141 | Produto 141 | efeito do dia da semana (1.24) não aplicado: a compra cobre semanas inteiras |
| SKU00326 | Produto 326 | efeito do dia da semana (1.26) não aplicado: a compra cobre semanas inteiras |
| SKU00314 | Produto 314 | efeito do dia da semana (1.29) não aplicado: a compra cobre semanas inteiras |
| SKU00135 | Produto 135 | efeito do dia da semana (0.67) não aplicado: a compra cobre semanas inteiras |
| SKU00352 | Produto 352 | efeito do dia da semana (1.33) não aplicado: a compra cobre semanas inteiras |
| SKU00151 | Produto 151 | efeito do dia da semana (1.05) não aplicado: a compra cobre semanas inteiras |
| SKU00291 | Produto 291 | efeito do dia da semana (1.04) não aplicado: a compra cobre semanas inteiras |
| SKU00218 | Produto 218 | efeito do dia da semana (1.06) não aplicado: a compra cobre semanas inteiras; previsão de 10.01/dia limitada a 9.42/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00367 | Produto 367 | efeito do dia da semana (0.96) não aplicado: a compra cobre semanas inteiras |
| SKU00054 | Produto 54 | efeito do dia da semana (1.29) não aplicado: a compra cobre semanas inteiras |
| SKU00399 | Produto 399 | efeito do dia da semana (0.91) não aplicado: a compra cobre semanas inteiras |
| SKU00473 | Produto 473 | efeito do dia da semana (0.93) não aplicado: a compra cobre semanas inteiras |
| SKU00189 | Produto 189 | efeito do dia da semana (0.61) não aplicado: a compra cobre semanas inteiras |
| SKU00138 | Produto 138 | efeito do dia da semana (0.92) não aplicado: a compra cobre semanas inteiras |
| SKU00026 | Produto 26 | efeito do dia da semana (1.01) não aplicado: a compra cobre semanas inteiras |
| SKU00253 | Produto 253 | efeito do dia da semana (1.11) não aplicado: a compra cobre semanas inteiras |
| SKU00020 | Produto 20 | efeito do dia da semana (0.71) não aplicado: a compra cobre semanas inteiras |
| SKU00237 | Produto 237 | efeito do dia da semana (0.91) não aplicado: a compra cobre semanas inteiras |
| SKU00452 | Produto 452 | efeito do dia da semana (1.23) não aplicado: a compra cobre semanas inteiras; previsão de 9.17/dia limitada a 8.50/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00402 | Produto 402 | efeito do dia da semana (0.80) não aplicado: a compra cobre semanas inteiras |
| SKU00251 | Produto 251 | efeito do dia da semana (0.92) não aplicado: a compra cobre semanas inteiras |
| SKU00046 | Produto 46 | efeito do dia da semana (1.07) não aplicado: a compra cobre semanas inteiras |
| SKU00069 | Produto 69 | efeito do dia da semana (0.79) não aplicado: a compra cobre semanas inteiras |
| SKU00495 | Produto 495 | efeito do dia da semana (1.18) não aplicado: a compra cobre semanas inteiras |
| SKU00130 | Produto 130 | efeito do dia da semana (1.18) não aplicado: a compra cobre semanas inteiras |
| SKU00373 | Produto 373 | efeito do dia da semana (0.93) não aplicado: a compra cobre semanas inteiras |
| SKU00185 | Produto 185 | efeito do dia da semana (0.96) não aplicado: a compra cobre semanas inteiras |
| SKU00154 | Produto 154 | efeito do dia da semana (0.56) não aplicado: a compra cobre semanas inteiras |
| SKU00164 | Produto 164 | efeito do dia da semana (1.16) não aplicado: a compra cobre semanas inteiras |
| SKU00331 | Produto 331 | efeito do dia da semana (1.15) não aplicado: a compra cobre semanas inteiras |
| SKU00053 | Produto 53 | efeito do dia da semana (1.43) não aplicado: a compra cobre semanas inteiras |
| SKU00213 | Produto 213 | efeito do dia da semana (1.08) não aplicado: a compra cobre semanas inteiras |
| SKU00004 | Produto 4 | efeito do dia da semana (1.05) não aplicado: a compra cobre semanas inteiras |
| SKU00289 | Produto 289 | efeito do dia da semana (0.98) não aplicado: a compra cobre semanas inteiras; previsão de 7.41/dia limitada a 6.58/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00175 | Produto 175 | efeito do dia da semana (0.98) não aplicado: a compra cobre semanas inteiras |
| SKU00182 | Produto 182 | efeito do dia da semana (1.31) não aplicado: a compra cobre semanas inteiras |
| SKU00113 | Produto 113 | efeito do dia da semana (0.95) não aplicado: a compra cobre semanas inteiras |
| SKU00419 | Produto 419 | efeito do dia da semana (0.81) não aplicado: a compra cobre semanas inteiras |
| SKU00259 | Produto 259 | efeito do dia da semana (0.97) não aplicado: a compra cobre semanas inteiras |
| SKU00003 | Produto 3 | efeito do dia da semana (1.36) não aplicado: a compra cobre semanas inteiras |
| SKU00493 | Produto 493 | efeito do dia da semana (1.17) não aplicado: a compra cobre semanas inteiras |
| SKU00016 | Produto 16 | efeito do dia da semana (1.25) não aplicado: a compra cobre semanas inteiras |
| SKU00405 | Produto 405 | efeito do dia da semana (0.81) não aplicado: a compra cobre semanas inteiras |
| SKU00353 | Produto 353 | efeito do dia da semana (0.94) não aplicado: a compra cobre semanas inteiras |
| SKU00282 | Produto 282 | efeito do dia da semana (0.92) não aplicado: a compra cobre semanas inteiras |
| SKU00365 | Produto 365 | efeito do dia da semana (1.09) não aplicado: a compra cobre semanas inteiras |
| SKU00241 | Produto 241 | efeito do dia da semana (0.97) não aplicado: a compra cobre semanas inteiras |
| SKU00230 | Produto 230 | efeito do dia da semana (0.96) não aplicado: a compra cobre semanas inteiras |
| SKU00444 | Produto 444 | efeito do dia da semana (1.16) não aplicado: a compra cobre semanas inteiras |
| SKU00310 | Produto 310 | efeito do dia da semana (1.10) não aplicado: a compra cobre semanas inteiras; previsão de 8.43/dia limitada a 8.38/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00443 | Produto 443 | efeito do dia da semana (0.85) não aplicado: a compra cobre semanas inteiras |
| SKU00204 | Produto 204 | efeito do dia da semana (0.93) não aplicado: a compra cobre semanas inteiras |
| SKU00058 | Produto 58 | efeito do dia da semana (1.26) não aplicado: a compra cobre semanas inteiras |
| SKU00281 | Produto 281 | efeito do dia da semana (1.32) não aplicado: a compra cobre semanas inteiras |
| SKU00274 | Produto 274 | efeito do dia da semana (1.16) não aplicado: a compra cobre semanas inteiras |
| SKU00075 | Produto 75 | histórico curto ou previsão com erro histórico alto |
| SKU00049 | Produto 49 | efeito do dia da semana (0.90) não aplicado: a compra cobre semanas inteiras |
| SKU00078 | Produto 78 | efeito do dia da semana (0.77) não aplicado: a compra cobre semanas inteiras |
| SKU00424 | Produto 424 | efeito do dia da semana (1.06) não aplicado: a compra cobre semanas inteiras |
| SKU00084 | Produto 84 | efeito do dia da semana (0.79) não aplicado: a compra cobre semanas inteiras |
| SKU00460 | Produto 460 | efeito do dia da semana (0.82) não aplicado: a compra cobre semanas inteiras |
| SKU00010 | Produto 10 | efeito do dia da semana (0.61) não aplicado: a compra cobre semanas inteiras |
| SKU00211 | Produto 211 | efeito do dia da semana (0.93) não aplicado: a compra cobre semanas inteiras |
| SKU00024 | Produto 24 | efeito do dia da semana (1.11) não aplicado: a compra cobre semanas inteiras |
| SKU00001 | Produto 1 | efeito do dia da semana (0.89) não aplicado: a compra cobre semanas inteiras |
| SKU00311 | Produto 311 | efeito do dia da semana (0.73) não aplicado: a compra cobre semanas inteiras |
| SKU00277 | Produto 277 | efeito do dia da semana (1.29) não aplicado: a compra cobre semanas inteiras |
| SKU00222 | Produto 222 | efeito do dia da semana (0.99) não aplicado: a compra cobre semanas inteiras |
| SKU00454 | Produto 454 | efeito do dia da semana (1.15) não aplicado: a compra cobre semanas inteiras |
| SKU00371 | Produto 371 | efeito do dia da semana (0.48) não aplicado: a compra cobre semanas inteiras; previsão de 8.13/dia limitada a 7.21/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00033 | Produto 33 | efeito do dia da semana (0.68) não aplicado: a compra cobre semanas inteiras |
| SKU00455 | Produto 455 | efeito do dia da semana (0.76) não aplicado: a compra cobre semanas inteiras |
| SKU00163 | Produto 163 | efeito do dia da semana (1.03) não aplicado: a compra cobre semanas inteiras |
| SKU00284 | Produto 284 | efeito do dia da semana (1.13) não aplicado: a compra cobre semanas inteiras |
| SKU00107 | Produto 107 | efeito do dia da semana (0.98) não aplicado: a compra cobre semanas inteiras |
| SKU00376 | Produto 376 | efeito do dia da semana (0.76) não aplicado: a compra cobre semanas inteiras |
| SKU00369 | Produto 369 | efeito do dia da semana (1.12) não aplicado: a compra cobre semanas inteiras |
| SKU00322 | Produto 322 | efeito do dia da semana (1.09) não aplicado: a compra cobre semanas inteiras |
| SKU00239 | Produto 239 | efeito do dia da semana (1.15) não aplicado: a compra cobre semanas inteiras |
| SKU00007 | Produto 7 | efeito do dia da semana (0.74) não aplicado: a compra cobre semanas inteiras |
| SKU00114 | Produto 114 | efeito do dia da semana (1.03) não aplicado: a compra cobre semanas inteiras |
| SKU00467 | Produto 467 | efeito do dia da semana (0.66) não aplicado: a compra cobre semanas inteiras |
| SKU00471 | Produto 471 | efeito do dia da semana (1.22) não aplicado: a compra cobre semanas inteiras |
| SKU00184 | Produto 184 | efeito do dia da semana (0.69) não aplicado: a compra cobre semanas inteiras |
| SKU00056 | Produto 56 | efeito do dia da semana (0.91) não aplicado: a compra cobre semanas inteiras |
| SKU00296 | Produto 296 | efeito do dia da semana (0.86) não aplicado: a compra cobre semanas inteiras |
| SKU00256 | Produto 256 | efeito do dia da semana (1.07) não aplicado: a compra cobre semanas inteiras |
| SKU00014 | Produto 14 | efeito do dia da semana (0.79) não aplicado: a compra cobre semanas inteiras |
| SKU00363 | Produto 363 | efeito do dia da semana (0.82) não aplicado: a compra cobre semanas inteiras; previsão de 9.24/dia limitada a 8.96/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00112 | Produto 112 | efeito do dia da semana (1.30) não aplicado: a compra cobre semanas inteiras |
| SKU00060 | Produto 60 | efeito do dia da semana (0.71) não aplicado: a compra cobre semanas inteiras |
| SKU00115 | Produto 115 | efeito do dia da semana (1.07) não aplicado: a compra cobre semanas inteiras |
| SKU00294 | Produto 294 | efeito do dia da semana (0.83) não aplicado: a compra cobre semanas inteiras |
| SKU00268 | Produto 268 | efeito do dia da semana (0.81) não aplicado: a compra cobre semanas inteiras |
| SKU00221 | Produto 221 | efeito do dia da semana (0.91) não aplicado: a compra cobre semanas inteiras |
| SKU00136 | Produto 136 | efeito do dia da semana (0.84) não aplicado: a compra cobre semanas inteiras |
| SKU00236 | Produto 236 | efeito do dia da semana (0.98) não aplicado: a compra cobre semanas inteiras |
| SKU00190 | Produto 190 | efeito do dia da semana (0.92) não aplicado: a compra cobre semanas inteiras |
| SKU00172 | Produto 172 | efeito do dia da semana (1.21) não aplicado: a compra cobre semanas inteiras |
| SKU00487 | Produto 487 | efeito do dia da semana (0.92) não aplicado: a compra cobre semanas inteiras |
| SKU00145 | Produto 145 | efeito do dia da semana (1.03) não aplicado: a compra cobre semanas inteiras |
| SKU00244 | Produto 244 | efeito do dia da semana (0.81) não aplicado: a compra cobre semanas inteiras |
| SKU00160 | Produto 160 | efeito do dia da semana (0.89) não aplicado: a compra cobre semanas inteiras |
| SKU00202 | Produto 202 | efeito do dia da semana (0.89) não aplicado: a compra cobre semanas inteiras |
| SKU00342 | Produto 342 | efeito do dia da semana (1.24) não aplicado: a compra cobre semanas inteiras |
| SKU00036 | Produto 36 | efeito do dia da semana (1.21) não aplicado: a compra cobre semanas inteiras |
| SKU00470 | Produto 470 | efeito do dia da semana (0.92) não aplicado: a compra cobre semanas inteiras |
| SKU00088 | Produto 88 | efeito do dia da semana (0.86) não aplicado: a compra cobre semanas inteiras |
| SKU00005 | Produto 5 | efeito do dia da semana (1.04) não aplicado: a compra cobre semanas inteiras |
| SKU00421 | Produto 421 | efeito do dia da semana (1.31) não aplicado: a compra cobre semanas inteiras |
| SKU00097 | Produto 97 | efeito do dia da semana (1.34) não aplicado: a compra cobre semanas inteiras |
| SKU00129 | Produto 129 | efeito do dia da semana (1.15) não aplicado: a compra cobre semanas inteiras |
| SKU00127 | Produto 127 | efeito do dia da semana (1.06) não aplicado: a compra cobre semanas inteiras |
| SKU00209 | Produto 209 | efeito do dia da semana (1.03) não aplicado: a compra cobre semanas inteiras |
| SKU00285 | Produto 285 | efeito do dia da semana (0.91) não aplicado: a compra cobre semanas inteiras; previsão de 8.96/dia limitada a 8.50/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00248 | Produto 248 | efeito do dia da semana (0.99) não aplicado: a compra cobre semanas inteiras |
| SKU00011 | Produto 11 | efeito do dia da semana (1.26) não aplicado: a compra cobre semanas inteiras |
| SKU00451 | Produto 451 | efeito do dia da semana (0.77) não aplicado: a compra cobre semanas inteiras |
| SKU00360 | Produto 360 | efeito do dia da semana (1.09) não aplicado: a compra cobre semanas inteiras |
| SKU00203 | Produto 203 | efeito do dia da semana (0.94) não aplicado: a compra cobre semanas inteiras |
| SKU00104 | Produto 104 | efeito do dia da semana (1.23) não aplicado: a compra cobre semanas inteiras |
| SKU00085 | Produto 85 | efeito do dia da semana (1.15) não aplicado: a compra cobre semanas inteiras |
| SKU00489 | Produto 489 | efeito do dia da semana (0.84) não aplicado: a compra cobre semanas inteiras |
| SKU00323 | Produto 323 | efeito do dia da semana (0.61) não aplicado: a compra cobre semanas inteiras |
| SKU00388 | Produto 388 | efeito do dia da semana (0.95) não aplicado: a compra cobre semanas inteiras |
| SKU00094 | Produto 94 | efeito do dia da semana (1.18) não aplicado: a compra cobre semanas inteiras |
| SKU00028 | Produto 28 | efeito do dia da semana (1.06) não aplicado: a compra cobre semanas inteiras |
| SKU00059 | Produto 59 | efeito do dia da semana (0.94) não aplicado: a compra cobre semanas inteiras |
| SKU00404 | Produto 404 | efeito do dia da semana (1.04) não aplicado: a compra cobre semanas inteiras |
| SKU00243 | Produto 243 | efeito do dia da semana (1.04) não aplicado: a compra cobre semanas inteiras |
| SKU00206 | Produto 206 | efeito do dia da semana (1.22) não aplicado: a compra cobre semanas inteiras |
| SKU00079 | Produto 79 | efeito do dia da semana (1.12) não aplicado: a compra cobre semanas inteiras |
| SKU00246 | Produto 246 | efeito do dia da semana (0.95) não aplicado: a compra cobre semanas inteiras |
| SKU00431 | Produto 431 | efeito do dia da semana (0.86) não aplicado: a compra cobre semanas inteiras |
| SKU00050 | Produto 50 | efeito do dia da semana (1.07) não aplicado: a compra cobre semanas inteiras |
| SKU00319 | Produto 319 | efeito do dia da semana (0.86) não aplicado: a compra cobre semanas inteiras |
| SKU00290 | Produto 290 | efeito do dia da semana (1.12) não aplicado: a compra cobre semanas inteiras |
| SKU00390 | Produto 390 | efeito do dia da semana (1.09) não aplicado: a compra cobre semanas inteiras |
| SKU00174 | Produto 174 | efeito do dia da semana (1.42) não aplicado: a compra cobre semanas inteiras |
| SKU00012 | Produto 12 | efeito do dia da semana (0.91) não aplicado: a compra cobre semanas inteiras |
| SKU00427 | Produto 427 | efeito do dia da semana (1.07) não aplicado: a compra cobre semanas inteiras |
| SKU00324 | Produto 324 | efeito do dia da semana (0.85) não aplicado: a compra cobre semanas inteiras; previsão de 7.52/dia limitada a 7.33/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00105 | Produto 105 | efeito do dia da semana (1.31) não aplicado: a compra cobre semanas inteiras |
| SKU00092 | Produto 92 | efeito do dia da semana (0.75) não aplicado: a compra cobre semanas inteiras |
| SKU00161 | Produto 161 | efeito do dia da semana (0.78) não aplicado: a compra cobre semanas inteiras |
| SKU00301 | Produto 301 | efeito do dia da semana (1.48) não aplicado: a compra cobre semanas inteiras |
| SKU00037 | Produto 37 | efeito do dia da semana (1.16) não aplicado: a compra cobre semanas inteiras |
| SKU00475 | Produto 475 | efeito do dia da semana (0.92) não aplicado: a compra cobre semanas inteiras |
| SKU00041 | Produto 41 | efeito do dia da semana (1.48) não aplicado: a compra cobre semanas inteiras |
| SKU00260 | Produto 260 | efeito do dia da semana (0.58) não aplicado: a compra cobre semanas inteiras |
| SKU00476 | Produto 476 | efeito do dia da semana (1.07) não aplicado: a compra cobre semanas inteiras |
| SKU00042 | Produto 42 | efeito do dia da semana (0.93) não aplicado: a compra cobre semanas inteiras |
| SKU00381 | Produto 381 | efeito do dia da semana (1.34) não aplicado: a compra cobre semanas inteiras |
| SKU00273 | Produto 273 | efeito do dia da semana (1.06) não aplicado: a compra cobre semanas inteiras |
| SKU00180 | Produto 180 | efeito do dia da semana (0.84) não aplicado: a compra cobre semanas inteiras |
| SKU00426 | Produto 426 | efeito do dia da semana (1.22) não aplicado: a compra cobre semanas inteiras |
| SKU00420 | Produto 420 | efeito do dia da semana (1.11) não aplicado: a compra cobre semanas inteiras |
| SKU00159 | Produto 159 | efeito do dia da semana (1.12) não aplicado: a compra cobre semanas inteiras |
| SKU00488 | Produto 488 | efeito do dia da semana (0.84) não aplicado: a compra cobre semanas inteiras |
| SKU00340 | Produto 340 | efeito do dia da semana (1.25) não aplicado: a compra cobre semanas inteiras |
| SKU00374 | Produto 374 | efeito do dia da semana (1.02) não aplicado: a compra cobre semanas inteiras |
| SKU00389 | Produto 389 | efeito do dia da semana (0.88) não aplicado: a compra cobre semanas inteiras |
| SKU00118 | Produto 118 | efeito do dia da semana (1.48) não aplicado: a compra cobre semanas inteiras |
| SKU00031 | Produto 31 | efeito do dia da semana (1.33) não aplicado: a compra cobre semanas inteiras; previsão de 8.45/dia limitada a 8.38/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00057 | Produto 57 | efeito do dia da semana (1.26) não aplicado: a compra cobre semanas inteiras |
| SKU00147 | Produto 147 | efeito do dia da semana (1.06) não aplicado: a compra cobre semanas inteiras; previsão de 8.73/dia limitada a 7.54/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00142 | Produto 142 | efeito do dia da semana (0.81) não aplicado: a compra cobre semanas inteiras |
| SKU00293 | Produto 293 | efeito do dia da semana (1.24) não aplicado: a compra cobre semanas inteiras |
| SKU00441 | Produto 441 | efeito do dia da semana (1.11) não aplicado: a compra cobre semanas inteiras |
| SKU00379 | Produto 379 | efeito do dia da semana (1.12) não aplicado: a compra cobre semanas inteiras |
| SKU00297 | Produto 297 | efeito do dia da semana (0.98) não aplicado: a compra cobre semanas inteiras |
| SKU00270 | Produto 270 | efeito do dia da semana (1.01) não aplicado: a compra cobre semanas inteiras |
| SKU00076 | Produto 76 | efeito do dia da semana (1.23) não aplicado: a compra cobre semanas inteiras |
| SKU00298 | Produto 298 | efeito do dia da semana (0.99) não aplicado: a compra cobre semanas inteiras |
| SKU00267 | Produto 267 | efeito do dia da semana (0.94) não aplicado: a compra cobre semanas inteiras |
| SKU00372 | Produto 372 | efeito do dia da semana (0.82) não aplicado: a compra cobre semanas inteiras |
| SKU00065 | Produto 65 | efeito do dia da semana (0.97) não aplicado: a compra cobre semanas inteiras |
| SKU00162 | Produto 162 | efeito do dia da semana (1.35) não aplicado: a compra cobre semanas inteiras |
| SKU00337 | Produto 337 | efeito do dia da semana (1.06) não aplicado: a compra cobre semanas inteiras |
| SKU00043 | Produto 43 | efeito do dia da semana (1.17) não aplicado: a compra cobre semanas inteiras |
| SKU00062 | Produto 62 | efeito do dia da semana (1.10) não aplicado: a compra cobre semanas inteiras |
| SKU00472 | Produto 472 | efeito do dia da semana (0.97) não aplicado: a compra cobre semanas inteiras |
| SKU00366 | Produto 366 | efeito do dia da semana (0.83) não aplicado: a compra cobre semanas inteiras; previsão de 8.27/dia limitada a 7.58/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00295 | Produto 295 | efeito do dia da semana (0.96) não aplicado: a compra cobre semanas inteiras; previsão de 8.30/dia limitada a 8.21/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00247 | Produto 247 | efeito do dia da semana (1.34) não aplicado: a compra cobre semanas inteiras |
| SKU00378 | Produto 378 | efeito do dia da semana (0.82) não aplicado: a compra cobre semanas inteiras |
| SKU00064 | Produto 64 | efeito do dia da semana (1.19) não aplicado: a compra cobre semanas inteiras |
| SKU00123 | Produto 123 | efeito do dia da semana (0.66) não aplicado: a compra cobre semanas inteiras |
| SKU00122 | Produto 122 | efeito do dia da semana (0.93) não aplicado: a compra cobre semanas inteiras; previsão de 9.84/dia limitada a 9.50/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00436 | Produto 436 | efeito do dia da semana (1.02) não aplicado: a compra cobre semanas inteiras |
| SKU00093 | Produto 93 | efeito do dia da semana (0.90) não aplicado: a compra cobre semanas inteiras |
| SKU00484 | Produto 484 | efeito do dia da semana (1.02) não aplicado: a compra cobre semanas inteiras |
| SKU00157 | Produto 157 | efeito do dia da semana (1.14) não aplicado: a compra cobre semanas inteiras |
| SKU00474 | Produto 474 | efeito do dia da semana (1.04) não aplicado: a compra cobre semanas inteiras |
| SKU00039 | Produto 39 | efeito do dia da semana (0.59) não aplicado: a compra cobre semanas inteiras |
| SKU00445 | Produto 445 | efeito do dia da semana (0.93) não aplicado: a compra cobre semanas inteiras |
| SKU00192 | Produto 192 | efeito do dia da semana (1.04) não aplicado: a compra cobre semanas inteiras; previsão de 8.03/dia limitada a 7.38/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00307 | Produto 307 | efeito do dia da semana (1.18) não aplicado: a compra cobre semanas inteiras |
| SKU00131 | Produto 131 | efeito do dia da semana (0.99) não aplicado: a compra cobre semanas inteiras |
| SKU00214 | Produto 214 | efeito do dia da semana (0.83) não aplicado: a compra cobre semanas inteiras |
| SKU00081 | Produto 81 | efeito do dia da semana (1.12) não aplicado: a compra cobre semanas inteiras |
| SKU00233 | Produto 233 | efeito do dia da semana (1.02) não aplicado: a compra cobre semanas inteiras |
| SKU00359 | Produto 359 | efeito do dia da semana (1.36) não aplicado: a compra cobre semanas inteiras |
| SKU00406 | Produto 406 | efeito do dia da semana (0.82) não aplicado: a compra cobre semanas inteiras |
| SKU00350 | Produto 350 | efeito do dia da semana (0.95) não aplicado: a compra cobre semanas inteiras |
| SKU00121 | Produto 121 | efeito do dia da semana (1.23) não aplicado: a compra cobre semanas inteiras |
| SKU00183 | Produto 183 | efeito do dia da semana (0.66) não aplicado: a compra cobre semanas inteiras |
| SKU00030 | Produto 30 | efeito do dia da semana (0.93) não aplicado: a compra cobre semanas inteiras |
| SKU00227 | Produto 227 | efeito do dia da semana (1.11) não aplicado: a compra cobre semanas inteiras |
| SKU00109 | Produto 109 | efeito do dia da semana (1.28) não aplicado: a compra cobre semanas inteiras |
| SKU00235 | Produto 235 | efeito do dia da semana (1.40) não aplicado: a compra cobre semanas inteiras |
| SKU00158 | Produto 158 | efeito do dia da semana (1.02) não aplicado: a compra cobre semanas inteiras |
| SKU00481 | Produto 481 | efeito do dia da semana (1.15) não aplicado: a compra cobre semanas inteiras; previsão de 8.54/dia limitada a 7.75/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00333 | Produto 333 | efeito do dia da semana (0.98) não aplicado: a compra cobre semanas inteiras |
| SKU00002 | Produto 2 | efeito do dia da semana (0.73) não aplicado: a compra cobre semanas inteiras |
| SKU00269 | Produto 269 | efeito do dia da semana (1.25) não aplicado: a compra cobre semanas inteiras |
| SKU00224 | Produto 224 | efeito do dia da semana (1.49) não aplicado: a compra cobre semanas inteiras |
| SKU00315 | Produto 315 | efeito do dia da semana (0.84) não aplicado: a compra cobre semanas inteiras |
| SKU00155 | Produto 155 | efeito do dia da semana (0.84) não aplicado: a compra cobre semanas inteiras |
| SKU00422 | Produto 422 | efeito do dia da semana (1.18) não aplicado: a compra cobre semanas inteiras |
| SKU00423 | Produto 423 | efeito do dia da semana (1.15) não aplicado: a compra cobre semanas inteiras |
| SKU00254 | Produto 254 | efeito do dia da semana (0.89) não aplicado: a compra cobre semanas inteiras |
| SKU00394 | Produto 394 | efeito do dia da semana (0.84) não aplicado: a compra cobre semanas inteiras |
| SKU00429 | Produto 429 | efeito do dia da semana (0.96) não aplicado: a compra cobre semanas inteiras |
| SKU00027 | Produto 27 | efeito do dia da semana (0.82) não aplicado: a compra cobre semanas inteiras |
| SKU00066 | Produto 66 | efeito do dia da semana (1.13) não aplicado: a compra cobre semanas inteiras |
| SKU00457 | Produto 457 | efeito do dia da semana (0.90) não aplicado: a compra cobre semanas inteiras |
| SKU00458 | Produto 458 | efeito do dia da semana (1.34) não aplicado: a compra cobre semanas inteiras |
| SKU00304 | Produto 304 | efeito do dia da semana (1.03) não aplicado: a compra cobre semanas inteiras |
| SKU00377 | Produto 377 | efeito do dia da semana (0.87) não aplicado: a compra cobre semanas inteiras |
| SKU00219 | Produto 219 | efeito do dia da semana (0.86) não aplicado: a compra cobre semanas inteiras |
| SKU00347 | Produto 347 | efeito do dia da semana (0.83) não aplicado: a compra cobre semanas inteiras |
| SKU00102 | Produto 102 | efeito do dia da semana (1.15) não aplicado: a compra cobre semanas inteiras |
| SKU00231 | Produto 231 | efeito do dia da semana (0.93) não aplicado: a compra cobre semanas inteiras |
| SKU00344 | Produto 344 | efeito do dia da semana (1.23) não aplicado: a compra cobre semanas inteiras |
| SKU00387 | Produto 387 | efeito do dia da semana (1.15) não aplicado: a compra cobre semanas inteiras |
| SKU00124 | Produto 124 | efeito do dia da semana (1.43) não aplicado: a compra cobre semanas inteiras |
| SKU00336 | Produto 336 | efeito do dia da semana (0.95) não aplicado: a compra cobre semanas inteiras |
| SKU00357 | Produto 357 | efeito do dia da semana (0.83) não aplicado: a compra cobre semanas inteiras |
| SKU00483 | Produto 483 | efeito do dia da semana (1.15) não aplicado: a compra cobre semanas inteiras |
| SKU00171 | Produto 171 | efeito do dia da semana (1.13) não aplicado: a compra cobre semanas inteiras |
| SKU00250 | Produto 250 | efeito do dia da semana (1.10) não aplicado: a compra cobre semanas inteiras |
| SKU00225 | Produto 225 | efeito do dia da semana (1.05) não aplicado: a compra cobre semanas inteiras |
| SKU00332 | Produto 332 | efeito do dia da semana (1.27) não aplicado: a compra cobre semanas inteiras |
| SKU00095 | Produto 95 | efeito do dia da semana (1.05) não aplicado: a compra cobre semanas inteiras |
| SKU00077 | Produto 77 | efeito do dia da semana (0.78) não aplicado: a compra cobre semanas inteiras |
| SKU00133 | Produto 133 | efeito do dia da semana (1.04) não aplicado: a compra cobre semanas inteiras; previsão de 9.97/dia limitada a 9.50/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00486 | Produto 486 | efeito do dia da semana (0.62) não aplicado: a compra cobre semanas inteiras |
| SKU00499 | Produto 499 | efeito do dia da semana (1.49) não aplicado: a compra cobre semanas inteiras; previsão de 7.10/dia limitada a 7.00/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00334 | Produto 334 | efeito do dia da semana (1.10) não aplicado: a compra cobre semanas inteiras |
| SKU00306 | Produto 306 | efeito do dia da semana (0.98) não aplicado: a compra cobre semanas inteiras |
| SKU00143 | Produto 143 | efeito do dia da semana (1.03) não aplicado: a compra cobre semanas inteiras |
| SKU00266 | Produto 266 | efeito do dia da semana (1.08) não aplicado: a compra cobre semanas inteiras |
| SKU00275 | Produto 275 | efeito do dia da semana (0.86) não aplicado: a compra cobre semanas inteiras; previsão de 7.18/dia limitada a 7.17/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00320 | Produto 320 | efeito do dia da semana (0.94) não aplicado: a compra cobre semanas inteiras |
| SKU00288 | Produto 288 | efeito do dia da semana (1.35) não aplicado: a compra cobre semanas inteiras |
| SKU00196 | Produto 196 | efeito do dia da semana (1.02) não aplicado: a compra cobre semanas inteiras |
| SKU00463 | Produto 463 | efeito do dia da semana (1.16) não aplicado: a compra cobre semanas inteiras |
| SKU00283 | Produto 283 | efeito do dia da semana (0.94) não aplicado: a compra cobre semanas inteiras |
| SKU00125 | Produto 125 | efeito do dia da semana (1.13) não aplicado: a compra cobre semanas inteiras |
| SKU00090 | Produto 90 | efeito do dia da semana (0.79) não aplicado: a compra cobre semanas inteiras |
| SKU00128 | Produto 128 | efeito do dia da semana (1.18) não aplicado: a compra cobre semanas inteiras |
| SKU00191 | Produto 191 | efeito do dia da semana (1.14) não aplicado: a compra cobre semanas inteiras; previsão de 8.47/dia limitada a 7.38/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00061 | Produto 61 | efeito do dia da semana (0.65) não aplicado: a compra cobre semanas inteiras |
| SKU00173 | Produto 173 | efeito do dia da semana (1.14) não aplicado: a compra cobre semanas inteiras; previsão de 8.19/dia limitada a 7.62/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00343 | Produto 343 | efeito do dia da semana (0.70) não aplicado: a compra cobre semanas inteiras |
| SKU00098 | Produto 98 | efeito do dia da semana (1.15) não aplicado: a compra cobre semanas inteiras |
| SKU00346 | Produto 346 | efeito do dia da semana (0.99) não aplicado: a compra cobre semanas inteiras |
| SKU00176 | Produto 176 | efeito do dia da semana (0.71) não aplicado: a compra cobre semanas inteiras |
| SKU00316 | Produto 316 | efeito do dia da semana (1.17) não aplicado: a compra cobre semanas inteiras |
| SKU00432 | Produto 432 | efeito do dia da semana (1.05) não aplicado: a compra cobre semanas inteiras; previsão de 8.51/dia limitada a 7.71/dia (1.25x a média dos últimos 30 dias) — sem evento comercial que justifique mais |
| SKU00330 | Produto 330 | efeito do dia da semana (1.26) não aplicado: a compra cobre semanas inteiras |
| SKU00165 | Produto 165 | efeito do dia da semana (0.94) não aplicado: a compra cobre semanas inteiras |
| SKU00013 | Produto 13 | efeito do dia da semana (1.25) não aplicado: a compra cobre semanas inteiras |
| SKU00015 | Produto 15 | efeito do dia da semana (0.90) não aplicado: a compra cobre semanas inteiras |
| SKU00317 | Produto 317 | efeito do dia da semana (1.02) não aplicado: a compra cobre semanas inteiras |
| SKU00355 | Produto 355 | efeito do dia da semana (1.19) não aplicado: a compra cobre semanas inteiras |
| SKU00025 | Produto 25 | efeito do dia da semana (1.02) não aplicado: a compra cobre semanas inteiras |
| SKU00226 | Produto 226 | efeito do dia da semana (0.92) não aplicado: a compra cobre semanas inteiras |
| SKU00083 | Produto 83 | efeito do dia da semana (0.57) não aplicado: a compra cobre semanas inteiras |
| SKU00100 | Produto 100 | efeito do dia da semana (0.78) não aplicado: a compra cobre semanas inteiras |
| SKU00089 | Produto 89 | efeito do dia da semana (0.80) não aplicado: a compra cobre semanas inteiras |
| SKU00047 | Produto 47 | efeito do dia da semana (1.02) não aplicado: a compra cobre semanas inteiras |
| SKU00263 | Produto 263 | efeito do dia da semana (1.08) não aplicado: a compra cobre semanas inteiras |
| SKU00045 | Produto 45 | efeito do dia da semana (1.06) não aplicado: a compra cobre semanas inteiras |
| SKU00111 | Produto 111 | efeito do dia da semana (0.90) não aplicado: a compra cobre semanas inteiras |
| SKU00150 | Produto 150 | efeito do dia da semana (1.18) não aplicado: a compra cobre semanas inteiras |
| SKU00023 | Produto 23 | efeito do dia da semana (0.98) não aplicado: a compra cobre semanas inteiras |
| SKU00199 | Produto 199 | efeito do dia da semana (1.14) não aplicado: a compra cobre semanas inteiras |
| SKU00106 | Produto 106 | efeito do dia da semana (0.81) não aplicado: a compra cobre semanas inteiras |
| SKU00303 | Produto 303 | efeito do dia da semana (0.77) não aplicado: a compra cobre semanas inteiras |
| SKU00152 | Produto 152 | efeito do dia da semana (1.25) não aplicado: a compra cobre semanas inteiras |
| SKU00415 | Produto 415 | efeito do dia da semana (1.11) não aplicado: a compra cobre semanas inteiras |
| SKU00491 | Produto 491 | efeito do dia da semana (1.30) não aplicado: a compra cobre semanas inteiras |
| SKU00440 | Produto 440 | efeito do dia da semana (1.11) não aplicado: a compra cobre semanas inteiras |
| SKU00318 | Produto 318 | efeito do dia da semana (1.20) não aplicado: a compra cobre semanas inteiras |
| SKU00080 | Produto 80 | efeito do dia da semana (0.73) não aplicado: a compra cobre semanas inteiras |
| SKU00450 | Produto 450 | efeito do dia da semana (0.93) não aplicado: a compra cobre semanas inteiras |
| SKU00382 | Produto 382 | efeito do dia da semana (0.96) não aplicado: a compra cobre semanas inteiras |
| SKU00194 | Produto 194 | efeito do dia da semana (0.99) não aplicado: a compra cobre semanas inteiras |
| SKU00403 | Produto 403 | efeito do dia da semana (0.72) não aplicado: a compra cobre semanas inteiras |
| SKU00335 | Produto 335 | efeito do dia da semana (1.06) não aplicado: a compra cobre semanas inteiras |
| SKU00437 | Produto 437 | efeito do dia da semana (0.71) não aplicado: a compra cobre semanas inteiras |
| SKU00178 | Produto 178 | efeito do dia da semana (1.06) não aplicado: a compra cobre semanas inteiras |
| SKU00018 | Produto 18 | efeito do dia da semana (1.14) não aplicado: a compra cobre semanas inteiras |
| SKU00416 | Produto 416 | efeito do dia da semana (1.09) não aplicado: a compra cobre semanas inteiras |
| SKU00144 | Produto 144 | efeito do dia da semana (0.90) não aplicado: a compra cobre semanas inteiras |
| SKU00361 | Produto 361 | efeito do dia da semana (1.07) não aplicado: a compra cobre semanas inteiras |
| SKU00395 | Produto 395 | efeito do dia da semana (0.66) não aplicado: a compra cobre semanas inteiras |
| SKU00469 | Produto 469 | efeito do dia da semana (0.87) não aplicado: a compra cobre semanas inteiras |
| SKU00400 | Produto 400 | efeito do dia da semana (1.29) não aplicado: a compra cobre semanas inteiras |
| SKU00201 | Produto 201 | efeito do dia da semana (1.04) não aplicado: a compra cobre semanas inteiras |
| SKU00140 | Produto 140 | efeito do dia da semana (0.75) não aplicado: a compra cobre semanas inteiras |
| SKU00063 | Produto 63 | efeito do dia da semana (1.07) não aplicado: a compra cobre semanas inteiras |
| SKU00478 | Produto 478 | efeito do dia da semana (0.98) não aplicado: a compra cobre semanas inteiras |
| SKU00498 | Produto 498 | efeito do dia da semana (1.00) não aplicado: a compra cobre semanas inteiras |
| SKU00074 | Produto 74 | efeito do dia da semana (0.99) não aplicado: a compra cobre semanas inteiras |
| SKU00462 | Produto 462 | efeito do dia da semana (1.05) não aplicado: a compra cobre semanas inteiras |
| SKU00292 | Produto 292 | efeito do dia da semana (0.99) não aplicado: a compra cobre semanas inteiras |
| SKU00465 | Produto 465 | efeito do dia da semana (0.85) não aplicado: a compra cobre semanas inteiras |
| SKU00264 | Produto 264 | efeito do dia da semana (1.13) não aplicado: a compra cobre semanas inteiras |
| SKU00034 | Produto 34 | efeito do dia da semana (1.38) não aplicado: a compra cobre semanas inteiras |
| SKU00339 | Produto 339 | efeito do dia da semana (1.48) não aplicado: a compra cobre semanas inteiras |
| SKU00401 | Produto 401 | efeito do dia da semana (1.50) não aplicado: a compra cobre semanas inteiras |
| SKU00091 | Produto 91 | efeito do dia da semana (1.10) não aplicado: a compra cobre semanas inteiras |
| SKU00048 | Produto 48 | efeito do dia da semana (0.97) não aplicado: a compra cobre semanas inteiras |
| SKU00134 | Produto 134 | efeito do dia da semana (0.92) não aplicado: a compra cobre semanas inteiras |
| SKU00207 | Produto 207 | efeito do dia da semana (0.92) não aplicado: a compra cobre semanas inteiras |
| SKU00070 | Produto 70 | efeito do dia da semana (0.93) não aplicado: a compra cobre semanas inteiras |
| SKU00354 | Produto 354 | efeito do dia da semana (1.27) não aplicado: a compra cobre semanas inteiras |
| SKU00212 | Produto 212 | efeito do dia da semana (1.25) não aplicado: a compra cobre semanas inteiras |
| SKU00492 | Produto 492 | histórico curto ou previsão com erro histórico alto |
| SKU00490 | Produto 490 | efeito do dia da semana (1.09) não aplicado: a compra cobre semanas inteiras |
| SKU00408 | Produto 408 | efeito do dia da semana (1.27) não aplicado: a compra cobre semanas inteiras |
| SKU00148 | Produto 148 | efeito do dia da semana (0.85) não aplicado: a compra cobre semanas inteiras |
| SKU00447 | Produto 447 | efeito do dia da semana (1.14) não aplicado: a compra cobre semanas inteiras |

## Pontos Críticos

- **SKU00464 — Produto 464**: ruptura estimada em 2026-12-01. Cobertura de 0.4 dia(s), menor que o lead time do fornecedor (15 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,3/dia, tendência de queda (0,88x), previsão 4,6/dia.
  - Fornecedores disponíveis: Beta (custo R$ 17,21, lead time 17d); Alfa (custo R$ 79,46, lead time 15d).
- **SKU00103 — Produto 103**: ruptura estimada em 2026-12-01. Cobertura de 0.4 dia(s), menor que o lead time do fornecedor (21 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 4,7/dia, tendência de queda (0,77x), previsão 3,6/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 11,36, lead time 26d); Beta (custo R$ 58,82, lead time 21d).
- **SKU00302 — Produto 302**: ruptura estimada em 2026-12-01. Cobertura de 0.8 dia(s), menor que o lead time do fornecedor (13 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 4,6/dia, tendência de queda (0,50x), previsão 2,3/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 33,37, lead time 20d); Beta (custo R$ 45,54, lead time 13d).
- **SKU00414 — Produto 414**: ruptura estimada em 2026-12-02. Cobertura de 1.2 dia(s), menor que o lead time do fornecedor (16 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,4/dia, tendência de alta (1,07x), previsão 5,7/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 10,38, lead time 21d); Beta (custo R$ 71,98, lead time 16d).
- **SKU00368 — Produto 368**: ruptura estimada em 2026-12-02. Cobertura de 1.2 dia(s), menor que o lead time do fornecedor (20 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,0/dia, tendência de alta (1,09x), previsão 6,6/dia.
  - Fornecedores disponíveis: Beta (custo R$ 9,14, lead time 20d); Alfa (custo R$ 47,26, lead time 27d).
- **SKU00453 — Produto 453**: ruptura estimada em 2026-12-02. Cobertura de 1.4 dia(s), menor que o lead time do fornecedor (18 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 4,7/dia, tendência de alta (1,34x), previsão 6,3/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 11,80, lead time 24d); Beta (custo R$ 74,76, lead time 18d).
- **SKU00271 — Produto 271**: ruptura estimada em 2026-12-02. Cobertura de 1.6 dia(s), menor que o lead time do fornecedor (6 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de queda (0,77x), previsão 4,5/dia.
  - Fornecedores disponíveis: Beta (custo R$ 49,57, lead time 26d); Alfa (custo R$ 69,17, lead time 6d).
- **SKU00384 — Produto 384**: ruptura estimada em 2026-12-02. Cobertura de 1.6 dia(s), menor que o lead time do fornecedor (21 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,4/dia, tendência de alta (1,15x), previsão 7,4/dia.
  - Fornecedores disponíveis: Beta (custo R$ 10,83, lead time 21d); Alfa (custo R$ 56,45, lead time 22d).
- **SKU00169 — Produto 169**: ruptura estimada em 2026-12-02. Cobertura de 1.7 dia(s), menor que o lead time do fornecedor (14 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,1/dia, tendência de alta (1,05x), previsão 5,4/dia.
  - Fornecedores disponíveis: Beta (custo R$ 60,13, lead time 14d); Alfa (custo R$ 68,89, lead time 16d).
- **SKU00396 — Produto 396**: ruptura estimada em 2026-12-02. Cobertura de 1.7 dia(s), menor que o lead time do fornecedor (15 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,6/dia, tendência de alta (1,50x), previsão 9,9/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 12,14, lead time 15d); Beta (custo R$ 37,40, lead time 19d).
- **SKU00428 — Produto 428**: ruptura estimada em 2026-12-02. Cobertura de 1.8 dia(s), menor que o lead time do fornecedor (20 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,8/dia, tendência de queda (0,89x), previsão 5,1/dia.
  - Fornecedores disponíveis: Beta (custo R$ 10,63, lead time 21d); Alfa (custo R$ 16,52, lead time 20d).
- **SKU00327 — Produto 327**: ruptura estimada em 2026-12-03. Cobertura de 2.5 dia(s), menor que o lead time do fornecedor (20 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, previsão 5,7/dia.
  - Fornecedores disponíveis: Beta (custo R$ 51,01, lead time 20d); Alfa (custo R$ 70,04, lead time 20d).
- **SKU00249 — Produto 249**: ruptura estimada em 2026-12-04. Cobertura de 3.1 dia(s), menor que o lead time do fornecedor (25 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, tendência de queda (0,50x), previsão 2,8/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 20,40, lead time 28d); Beta (custo R$ 74,72, lead time 25d).
- **SKU00149 — Produto 149**: ruptura estimada em 2026-12-04. Cobertura de 3.2 dia(s), menor que o lead time do fornecedor (16 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,6/dia, tendência de queda (0,90x), previsão 5,9/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 56,19, lead time 21d); Beta (custo R$ 77,12, lead time 16d).
- **SKU00351 — Produto 351**: ruptura estimada em 2026-12-04. Cobertura de 3.2 dia(s), menor que o lead time do fornecedor (5 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,3/dia, previsão 5,3/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 35,15, lead time 5d); Beta (custo R$ 68,50, lead time 28d).
- **SKU00386 — Produto 386**: ruptura estimada em 2026-12-04. Cobertura de 3.5 dia(s), menor que o lead time do fornecedor (21 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, tendência de alta (1,35x), previsão 7,7/dia.
  - Fornecedores disponíveis: Beta (custo R$ 26,74, lead time 29d); Alfa (custo R$ 27,13, lead time 21d).
- **SKU00216 — Produto 216**: ruptura estimada em 2026-12-04. Cobertura de 3.6 dia(s), menor que o lead time do fornecedor (12 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,9/dia, tendência de alta (1,19x), previsão 8,2/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 10,22, lead time 12d); Beta (custo R$ 64,31, lead time 28d).
- **SKU00279 — Produto 279**: ruptura estimada em 2026-12-04. Cobertura de 3.8 dia(s), menor que o lead time do fornecedor (19 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 7,2/dia, tendência de alta (1,19x), previsão 8,6/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 15,47, lead time 28d); Beta (custo R$ 30,81, lead time 19d).
- **SKU00278 — Produto 278**: ruptura estimada em 2026-12-05. Cobertura de 4.4 dia(s), menor que o lead time do fornecedor (19 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de queda (0,91x), previsão 5,3/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 8,01, lead time 24d); Beta (custo R$ 44,17, lead time 19d).
- **SKU00000 — Produto 0**: ruptura estimada em 2026-12-05. Cobertura de 4.6 dia(s), menor que o lead time do fornecedor (7 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,4/dia, tendência de alta (1,20x), previsão 7,6/dia.
  - Fornecedores disponíveis: Beta (custo R$ 23,59, lead time 11d); Alfa (custo R$ 70,06, lead time 7d).
- **SKU00245 — Produto 245**: ruptura estimada em 2026-12-05. Cobertura de 4.7 dia(s), menor que o lead time do fornecedor (13 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,4/dia, tendência de queda (0,82x), previsão 5,2/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 48,93, lead time 13d); Beta (custo R$ 55,96, lead time 16d).
- **SKU00017 — Produto 17**: ruptura estimada em 2026-12-06. Cobertura de 5.0 dia(s), menor que o lead time do fornecedor (10 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,9/dia, tendência de alta (1,50x), previsão 10,4/dia.
  - Fornecedores disponíveis: Beta (custo R$ 41,07, lead time 21d); Alfa (custo R$ 76,16, lead time 10d).
- **SKU00217 — Produto 217**: ruptura estimada em 2026-12-06. Cobertura de 5.5 dia(s), menor que o lead time do fornecedor (10 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 4,6/dia, tendência de alta (1,50x), previsão 7,0/dia.
  - Fornecedores disponíveis: Beta (custo R$ 13,39, lead time 10d); Alfa (custo R$ 71,36, lead time 11d).
- **SKU00068 — Produto 68**: ruptura estimada em 2026-12-06. Cobertura de 5.5 dia(s), menor que o lead time do fornecedor (21 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,1/dia, tendência de queda (0,74x), previsão 4,5/dia.
  - Fornecedores disponíveis: Beta (custo R$ 32,37, lead time 21d); Alfa (custo R$ 50,06, lead time 22d).
- **SKU00126 — Produto 126**: ruptura estimada em 2026-12-06. Cobertura de 5.5 dia(s), menor que o lead time do fornecedor (23 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,3/dia, tendência de queda (0,50x), previsão 3,2/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 22,12, lead time 26d); Beta (custo R$ 74,78, lead time 23d).
- **SKU00006 — Produto 6**: ruptura estimada em 2026-12-06. Cobertura de 5.7 dia(s), menor que o lead time do fornecedor (17 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,1/dia, tendência de alta (1,17x), previsão 6,0/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 34,52, lead time 17d); Beta (custo R$ 42,84, lead time 25d).
- **SKU00430 — Produto 430**: ruptura estimada em 2026-12-06. Cobertura de 5.9 dia(s), menor que o lead time do fornecedor (8 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,6/dia, tendência de queda (0,50x), previsão 3,3/dia.
  - Fornecedores disponíveis: Beta (custo R$ 32,67, lead time 8d); Alfa (custo R$ 77,71, lead time 18d).
- **SKU00009 — Produto 9**: ruptura estimada em 2026-12-06. Cobertura de 6.0 dia(s), menor que o lead time do fornecedor (12 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de queda (0,97x), previsão 5,7/dia.
  - Fornecedores disponíveis: Beta (custo R$ 12,63, lead time 28d); Alfa (custo R$ 33,02, lead time 12d).
- **SKU00117 — Produto 117**: ruptura estimada em 2026-12-07. Cobertura de 6.1 dia(s), menor que o lead time do fornecedor (15 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,9/dia, tendência de alta (1,39x), previsão 9,6/dia.
  - Fornecedores disponíveis: Beta (custo R$ 37,47, lead time 24d); Alfa (custo R$ 76,65, lead time 15d).
- **SKU00257 — Produto 257**: ruptura estimada em 2026-12-07. Cobertura de 6.1 dia(s), menor que o lead time do fornecedor (19 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,2/dia, tendência de queda (0,85x), previsão 5,3/dia.
  - Fornecedores disponíveis: Beta (custo R$ 35,65, lead time 19d); Alfa (custo R$ 49,20, lead time 24d).
- **SKU00358 — Produto 358**: ruptura estimada em 2026-12-07. Cobertura de 6.5 dia(s), menor que o lead time do fornecedor (9 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,6/dia, tendência de queda (0,69x), previsão 3,9/dia.
  - Fornecedores disponíveis: Beta (custo R$ 22,88, lead time 15d); Alfa (custo R$ 26,59, lead time 9d).
- **SKU00435 — Produto 435**: ruptura estimada em 2026-12-07. Cobertura de 6.5 dia(s), menor que o lead time do fornecedor (16 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,0/dia, tendência de alta (1,50x), previsão 7,5/dia.
  - Fornecedores disponíveis: Beta (custo R$ 10,34, lead time 26d); Alfa (custo R$ 55,56, lead time 16d).
- **SKU00321 — Produto 321**: ruptura estimada em 2026-12-07. Cobertura de 6.7 dia(s), menor que o lead time do fornecedor (8 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,3/dia, tendência de alta (1,21x), previsão 6,5/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 41,08, lead time 8d); Beta (custo R$ 61,10, lead time 11d).
- **SKU00086 — Produto 86**: ruptura estimada em 2026-12-08. Cobertura de 7.2 dia(s), menor que o lead time do fornecedor (9 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,1/dia, tendência de queda (0,67x), previsão 4,1/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 25,85, lead time 19d); Beta (custo R$ 52,53, lead time 9d).
- **SKU00479 — Produto 479**: ruptura estimada em 2026-12-08. Cobertura de 7.3 dia(s), menor que o lead time do fornecedor (23 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, tendência de queda (0,89x), previsão 5,1/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 36,95, lead time 26d); Beta (custo R$ 42,69, lead time 23d).
- **SKU00156 — Produto 156**: ruptura estimada em 2026-12-08. Cobertura de 7.5 dia(s), menor que o lead time do fornecedor (20 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, tendência de queda (0,82x), previsão 4,7/dia.
  - Fornecedores disponíveis: Beta (custo R$ 28,93, lead time 20d); Alfa (custo R$ 71,57, lead time 25d).
- **SKU00407 — Produto 407**: ruptura estimada em 2026-12-08. Cobertura de 7.6 dia(s), menor que o lead time do fornecedor (9 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,3/dia, tendência de alta (1,50x), previsão 7,9/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 47,06, lead time 20d); Beta (custo R$ 52,75, lead time 9d).
- **SKU00385 — Produto 385**: ruptura estimada em 2026-12-08. Cobertura de 7.8 dia(s), menor que o lead time do fornecedor (23 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,4/dia, tendência de queda (0,98x), previsão 6,2/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 28,07, lead time 27d); Beta (custo R$ 56,67, lead time 23d).
- **SKU00466 — Produto 466**: ruptura estimada em 2026-12-08. Cobertura de 8.0 dia(s), menor que o lead time do fornecedor (13 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,5/dia, tendência de alta (1,50x), previsão 8,3/dia.
  - Fornecedores disponíveis: Beta (custo R$ 7,97, lead time 20d); Alfa (custo R$ 74,58, lead time 13d).
- **SKU00442 — Produto 442**: ruptura estimada em 2026-12-09. Cobertura de 8.0 dia(s), menor que o lead time do fornecedor (13 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,5/dia, tendência de queda (0,97x), previsão 6,4/dia.
  - Fornecedores disponíveis: Beta (custo R$ 13,15, lead time 13d); Alfa (custo R$ 33,03, lead time 22d).
- **SKU00312 — Produto 312**: ruptura estimada em 2026-12-09. Cobertura de 8.5 dia(s), menor que o lead time do fornecedor (12 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,6/dia, tendência de queda (0,80x), previsão 4,5/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 54,69, lead time 12d); Beta (custo R$ 77,04, lead time 24d).
- **SKU00195 — Produto 195**: ruptura estimada em 2026-12-09. Cobertura de 8.8 dia(s), menor que o lead time do fornecedor (19 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 4,8/dia, tendência de queda (0,50x), previsão 2,4/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 58,98, lead time 27d); Beta (custo R$ 73,03, lead time 19d).
- **SKU00240 — Produto 240**: ruptura estimada em 2026-12-09. Cobertura de 8.9 dia(s), menor que o lead time do fornecedor (11 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,5/dia, tendência de alta (1,16x), previsão 6,3/dia.
  - Fornecedores disponíveis: Beta (custo R$ 33,90, lead time 13d); Alfa (custo R$ 67,00, lead time 11d).
- **SKU00459 — Produto 459**: ruptura estimada em 2026-12-10. Cobertura de 9.3 dia(s), menor que o lead time do fornecedor (12 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,2/dia, tendência de queda (0,50x), previsão 2,6/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 31,16, lead time 17d); Beta (custo R$ 39,99, lead time 12d).
- **SKU00411 — Produto 411**: ruptura estimada em 2026-12-10. Cobertura de 9.6 dia(s), menor que o lead time do fornecedor (11 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,6/dia, tendência de alta (1,50x), previsão 9,9/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 18,28, lead time 29d); Beta (custo R$ 25,63, lead time 11d).
- **SKU00167 — Produto 167**: ruptura estimada em 2026-12-10. Cobertura de 9.7 dia(s), menor que o lead time do fornecedor (15 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, tendência de alta (1,20x), previsão 6,8/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 46,47, lead time 28d); Beta (custo R$ 68,43, lead time 15d).
- **SKU00456 — Produto 456**: ruptura estimada em 2026-12-10. Cobertura de 9.8 dia(s), menor que o lead time do fornecedor (26 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,1/dia, tendência de queda (0,75x), previsão 4,6/dia.
  - Fornecedores disponíveis: Beta (custo R$ 18,99, lead time 27d); Alfa (custo R$ 44,80, lead time 26d).
- **SKU00177 — Produto 177**: ruptura estimada em 2026-12-10. Cobertura de 9.9 dia(s), menor que o lead time do fornecedor (12 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,0/dia, tendência de alta (1,08x), previsão 6,5/dia.
  - Fornecedores disponíveis: Beta (custo R$ 37,59, lead time 14d); Alfa (custo R$ 44,73, lead time 12d).
- **SKU00305 — Produto 305**: ruptura estimada em 2026-12-11. Cobertura de 10.0 dia(s), menor que o lead time do fornecedor (22 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de queda (0,50x), previsão 3,0/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 19,09, lead time 22d); Beta (custo R$ 42,32, lead time 25d).
- **SKU00261 — Produto 261**: ruptura estimada em 2026-12-11. Cobertura de 10.1 dia(s), menor que o lead time do fornecedor (18 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,3/dia, tendência de alta (1,07x), previsão 6,8/dia.
  - Fornecedores disponíveis: Beta (custo R$ 17,45, lead time 18d); Alfa (custo R$ 33,39, lead time 29d).
- **SKU00362 — Produto 362**: ruptura estimada em 2026-12-11. Cobertura de 10.8 dia(s), menor que o lead time do fornecedor (16 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,6/dia, tendência de alta (1,25x), previsão 8,2/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 59,14, lead time 16d); Beta (custo R$ 78,81, lead time 25d).
- **SKU00325 — Produto 325**: ruptura estimada em 2026-12-12. Cobertura de 11.2 dia(s), menor que o lead time do fornecedor (14 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,8/dia, tendência de alta (1,43x), previsão 8,2/dia.
  - Fornecedores disponíveis: Beta (custo R$ 32,70, lead time 22d); Alfa (custo R$ 37,91, lead time 14d).
- **SKU00252 — Produto 252**: ruptura estimada em 2026-12-12. Cobertura de 11.5 dia(s), menor que o lead time do fornecedor (16 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,0/dia, tendência de queda (0,50x), previsão 3,0/dia.
  - Fornecedores disponíveis: Beta (custo R$ 35,09, lead time 16d); Alfa (custo R$ 79,75, lead time 22d).
- **SKU00101 — Produto 101**: ruptura estimada em 2026-12-12. Cobertura de 11.6 dia(s), menor que o lead time do fornecedor (15 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,8/dia, tendência de queda (0,50x), previsão 2,9/dia.
  - Fornecedores disponíveis: Beta (custo R$ 27,42, lead time 24d); Alfa (custo R$ 31,10, lead time 15d).
- **SKU00258 — Produto 258**: ruptura estimada em 2026-12-12. Cobertura de 11.6 dia(s), menor que o lead time do fornecedor (14 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, tendência de queda (0,79x), previsão 4,5/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 52,49, lead time 15d); Beta (custo R$ 74,96, lead time 14d).
- **SKU00397 — Produto 397**: ruptura estimada em 2026-12-12. Cobertura de 11.7 dia(s), menor que o lead time do fornecedor (14 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,6/dia, tendência de alta (1,19x), previsão 6,7/dia.
  - Fornecedores disponíveis: Beta (custo R$ 47,75, lead time 22d); Alfa (custo R$ 60,01, lead time 14d).
- **SKU00425 — Produto 425**: ruptura estimada em 2026-12-13. Cobertura de 12.7 dia(s), menor que o lead time do fornecedor (17 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,1/dia, tendência de queda (0,82x), previsão 5,0/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 5,90, lead time 17d); Beta (custo R$ 77,77, lead time 26d).
- **SKU00383 — Produto 383**: ruptura estimada em 2026-12-14. Cobertura de 13.1 dia(s), menor que o lead time do fornecedor (23 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 7,4/dia, tendência de queda (0,51x), previsão 3,7/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 16,51, lead time 24d); Beta (custo R$ 68,16, lead time 23d).
- **SKU00205 — Produto 205**: ruptura estimada em 2026-12-14. Cobertura de 13.4 dia(s), menor que o lead time do fornecedor (14 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,2/dia, tendência de alta (1,29x), previsão 7,9/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 50,77, lead time 22d); Beta (custo R$ 75,20, lead time 14d).
- **SKU00313 — Produto 313**: ruptura estimada em 2026-12-14. Cobertura de 13.5 dia(s), menor que o lead time do fornecedor (20 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,0/dia, tendência de alta (1,50x), previsão 9,0/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 36,88, lead time 22d); Beta (custo R$ 42,93, lead time 20d).
- **SKU00485 — Produto 485**: ruptura estimada em 2026-12-14. Cobertura de 14.0 dia(s), menor que o lead time do fornecedor (14 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,4/dia, tendência de alta (1,24x), previsão 6,7/dia.
  - Fornecedores disponíveis: Beta (custo R$ 9,41, lead time 14d); Alfa (custo R$ 47,29, lead time 28d).
- **SKU00096 — Produto 96**: ruptura estimada em 2026-12-16. Cobertura de 15.2 dia(s), menor que o lead time do fornecedor (28 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,3/dia, tendência de queda (0,91x), previsão 5,7/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 13,20, lead time 28d); Beta (custo R$ 58,49, lead time 28d).
- **SKU00210 — Produto 210**: ruptura estimada em 2026-12-16. Cobertura de 15.5 dia(s), menor que o lead time do fornecedor (20 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,2/dia, tendência de alta (1,28x), previsão 6,7/dia.
  - Fornecedores disponíveis: Beta (custo R$ 24,34, lead time 20d); Alfa (custo R$ 53,36, lead time 22d).
- **SKU00087 — Produto 87**: ruptura estimada em 2026-12-16. Cobertura de 15.5 dia(s), menor que o lead time do fornecedor (22 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,6/dia, tendência de alta (1,21x), previsão 8,0/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 51,53, lead time 22d); Beta (custo R$ 62,11, lead time 26d).
- **SKU00418 — Produto 418**: ruptura estimada em 2026-12-16. Cobertura de 15.8 dia(s), menor que o lead time do fornecedor (23 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de alta (1,02x), previsão 6,0/dia.
  - Fornecedores disponíveis: Beta (custo R$ 8,45, lead time 23d); Alfa (custo R$ 31,97, lead time 28d).
- **SKU00022 — Produto 22**: ruptura estimada em 2026-12-16. Cobertura de 16.0 dia(s), menor que o lead time do fornecedor (19 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,4/dia, tendência de queda (0,54x), previsão 2,9/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 75,20, lead time 19d); Beta (custo R$ 76,92, lead time 23d).
- **SKU00398 — Produto 398**: ruptura estimada em 2026-12-17. Cobertura de 16.5 dia(s), menor que o lead time do fornecedor (29 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, tendência de alta (1,18x), previsão 6,8/dia.
  - Fornecedores disponíveis: Beta (custo R$ 52,00, lead time 29d); Alfa (custo R$ 75,58, lead time 29d).
- **SKU00341 — Produto 341**: ruptura estimada em 2026-12-19. Cobertura de 18.0 dia(s), menor que o lead time do fornecedor (21 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,0/dia, tendência de alta (1,04x), previsão 6,2/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 20,98, lead time 23d); Beta (custo R$ 47,84, lead time 21d).
- **SKU00446 — Produto 446**: ruptura estimada em 2026-12-19. Cobertura de 18.2 dia(s), menor que o lead time do fornecedor (23 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,0/dia, tendência de alta (1,50x), previsão 7,4/dia.
  - Fornecedores disponíveis: Beta (custo R$ 6,67, lead time 25d); Alfa (custo R$ 63,71, lead time 23d).
- **SKU00308 — Produto 308**: ruptura estimada em 2026-12-21. Cobertura de 20.0 dia(s), menor que o lead time do fornecedor (22 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,7/dia, tendência de queda (0,72x), previsão 4,9/dia.
  - Fornecedores disponíveis: Beta (custo R$ 8,81, lead time 22d); Alfa (custo R$ 22,10, lead time 23d).
- **SKU00029 — Produto 29**: ruptura estimada em 2026-12-23. Cobertura de 22.4 dia(s), menor que o lead time do fornecedor (23 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de alta (1,33x), previsão 7,9/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 55,34, lead time 28d); Beta (custo R$ 72,38, lead time 23d).
- **SKU00409 — Produto 409**: ruptura estimada em 2026-12-01. Cobertura de 0.7 dia(s), menor que o lead time do fornecedor (18 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,8/dia, tendência de queda (0,65x), previsão 4,5/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 19,15, lead time 18d); Beta (custo R$ 38,47, lead time 18d).
- **SKU00299 — Produto 299**: ruptura estimada em 2026-12-02. Cobertura de 1.1 dia(s), menor que o lead time do fornecedor (14 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,4/dia, tendência de alta (1,14x), previsão 7,3/dia.
  - Fornecedores disponíveis: Beta (custo R$ 20,14, lead time 21d); Alfa (custo R$ 45,29, lead time 14d).
- **SKU00116 — Produto 116**: ruptura estimada em 2026-12-02. Cobertura de 2.0 dia(s), menor que o lead time do fornecedor (9 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,6/dia, previsão 6,6/dia.
  - Fornecedores disponíveis: Beta (custo R$ 12,64, lead time 9d); Alfa (custo R$ 18,89, lead time 11d).
- **SKU00146 — Produto 146**: ruptura estimada em 2026-12-03. Cobertura de 2.7 dia(s), menor que o lead time do fornecedor (11 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de queda (0,71x), previsão 4,1/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 47,52, lead time 18d); Beta (custo R$ 78,76, lead time 11d).
- **SKU00055 — Produto 55**: ruptura estimada em 2026-12-03. Cobertura de 2.9 dia(s), menor que o lead time do fornecedor (8 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,3/dia, tendência de alta (1,04x), previsão 5,5/dia.
  - Fornecedores disponíveis: Beta (custo R$ 15,06, lead time 8d); Alfa (custo R$ 40,56, lead time 22d).
- **SKU00044 — Produto 44**: ruptura estimada em 2026-12-04. Cobertura de 3.7 dia(s), menor que o lead time do fornecedor (11 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,1/dia, tendência de queda (0,93x), previsão 5,7/dia.
  - Fornecedores disponíveis: Beta (custo R$ 65,07, lead time 11d); Alfa (custo R$ 68,71, lead time 29d).
- **SKU00438 — Produto 438**: ruptura estimada em 2026-12-06. Cobertura de 5.3 dia(s), menor que o lead time do fornecedor (9 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,8/dia, tendência de queda (0,50x), previsão 2,9/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 53,81, lead time 25d); Beta (custo R$ 71,38, lead time 9d).
- **SKU00364 — Produto 364**: ruptura estimada em 2026-12-06. Cobertura de 5.4 dia(s), menor que o lead time do fornecedor (10 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, tendência de alta (1,50x), previsão 8,6/dia.
  - Fornecedores disponíveis: Beta (custo R$ 26,30, lead time 20d); Alfa (custo R$ 35,93, lead time 10d).
- **SKU00197 — Produto 197**: ruptura estimada em 2026-12-06. Cobertura de 5.4 dia(s), menor que o lead time do fornecedor (16 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de alta (1,50x), previsão 8,8/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 14,44, lead time 16d); Beta (custo R$ 55,06, lead time 25d).
- **SKU00496 — Produto 496**: ruptura estimada em 2026-12-06. Cobertura de 5.7 dia(s), menor que o lead time do fornecedor (17 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,5/dia, tendência de alta (1,50x), previsão 8,3/dia.
  - Fornecedores disponíveis: Beta (custo R$ 29,01, lead time 17d); Alfa (custo R$ 70,72, lead time 27d).
- **SKU00032 — Produto 32**: ruptura estimada em 2026-12-07. Cobertura de 6.7 dia(s), menor que o lead time do fornecedor (9 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,4/dia, tendência de queda (0,85x), previsão 4,6/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 59,73, lead time 23d); Beta (custo R$ 75,21, lead time 9d).
- **SKU00272 — Produto 272**: ruptura estimada em 2026-12-07. Cobertura de 6.9 dia(s), menor que o lead time do fornecedor (7 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,1/dia, tendência de alta (1,50x), previsão 9,1/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 33,08, lead time 29d); Beta (custo R$ 65,82, lead time 7d).
- **SKU00208 — Produto 208**: ruptura estimada em 2026-12-14. Cobertura de 13.9 dia(s), menor que o lead time do fornecedor (28 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,1/dia, tendência de alta (1,14x), previsão 6,9/dia.
  - Fornecedores disponíveis: Beta (custo R$ 60,87, lead time 28d); Alfa (custo R$ 68,25, lead time 28d).
- **SKU00412 — Produto 412**: ruptura estimada em 2026-12-15. Cobertura de 14.7 dia(s), menor que o lead time do fornecedor (22 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,8/dia, tendência de alta (1,29x), previsão 7,5/dia.
  - Fornecedores disponíveis: Beta (custo R$ 6,63, lead time 28d); Alfa (custo R$ 9,12, lead time 22d).
- **SKU00494 — Produto 494**: ruptura estimada em 2026-12-16. Cobertura de 15.4 dia(s), menor que o lead time do fornecedor (16 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,3/dia, tendência de alta (1,46x), previsão 7,7/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 10,04, lead time 16d); Beta (custo R$ 54,03, lead time 19d).
- **SKU00188 — Produto 188**: ruptura estimada em 2026-12-18. Cobertura de 17.6 dia(s), menor que o lead time do fornecedor (24 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,2/dia, tendência de queda (0,86x), previsão 4,5/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 16,42, lead time 24d); Beta (custo R$ 34,47, lead time 24d).
- **SKU00223 — Produto 223**: ruptura estimada em 2026-12-18. Cobertura de 17.6 dia(s), menor que o lead time do fornecedor (22 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 4,8/dia, tendência de queda (0,50x), previsão 2,4/dia.
  - Fornecedores disponíveis: Beta (custo R$ 29,12, lead time 28d); Alfa (custo R$ 66,59, lead time 22d).
- **SKU00380 — Produto 380**: ruptura estimada em 2026-12-01. Cobertura de 0.4 dia(s), menor que o lead time do fornecedor (5 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,7/dia, tendência de queda (0,66x), previsão 3,8/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 63,08, lead time 23d); Beta (custo R$ 71,16, lead time 5d).
- **SKU00477 — Produto 477**: ruptura estimada em 2026-12-02. Cobertura de 1.1 dia(s), menor que o lead time do fornecedor (21 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,3/dia, tendência de alta (1,14x), previsão 6,1/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 8,18, lead time 29d); Beta (custo R$ 24,89, lead time 21d).
- **SKU00232 — Produto 232**: ruptura estimada em 2026-12-02. Cobertura de 1.5 dia(s), menor que o lead time do fornecedor (15 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de queda (0,50x), previsão 3,0/dia.
  - Fornecedores disponíveis: Beta (custo R$ 13,92, lead time 21d); Alfa (custo R$ 20,63, lead time 15d).
- **SKU00137 — Produto 137**: ruptura estimada em 2026-12-02. Cobertura de 1.6 dia(s), menor que o lead time do fornecedor (12 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,5/dia, tendência de alta (1,35x), previsão 7,4/dia.
  - Fornecedores disponíveis: Beta (custo R$ 28,79, lead time 12d); Alfa (custo R$ 58,11, lead time 21d).
- **SKU00035 — Produto 35**: ruptura estimada em 2026-12-06. Cobertura de 5.3 dia(s), menor que o lead time do fornecedor (16 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,3/dia, tendência de queda (0,73x), previsão 3,9/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 14,14, lead time 26d); Beta (custo R$ 56,46, lead time 16d).
- **SKU00132 — Produto 132**: ruptura estimada em 2026-12-06. Cobertura de 5.4 dia(s), menor que o lead time do fornecedor (12 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de alta (1,13x), previsão 6,6/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 69,16, lead time 27d); Beta (custo R$ 73,91, lead time 12d).
- **SKU00242 — Produto 242**: ruptura estimada em 2026-12-07. Cobertura de 6.3 dia(s), menor que o lead time do fornecedor (14 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,4/dia, tendência de alta (1,08x), previsão 5,9/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 9,96, lead time 20d); Beta (custo R$ 20,92, lead time 14d).
- **SKU00170 — Produto 170**: ruptura estimada em 2026-12-07. Cobertura de 6.3 dia(s), menor que o lead time do fornecedor (23 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 4,9/dia, tendência de alta (1,35x), previsão 6,6/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 32,84, lead time 23d); Beta (custo R$ 62,00, lead time 25d).
- **SKU00417 — Produto 417**: ruptura estimada em 2026-12-07. Cobertura de 6.6 dia(s), menor que o lead time do fornecedor (9 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,3/dia, tendência de queda (0,92x), previsão 5,7/dia.
  - Fornecedores disponíveis: Beta (custo R$ 27,52, lead time 26d); Alfa (custo R$ 76,49, lead time 9d).
- **SKU00309 — Produto 309**: ruptura estimada em 2026-12-07. Cobertura de 6.7 dia(s), menor que o lead time do fornecedor (17 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,3/dia, tendência de queda (0,87x), previsão 5,5/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 40,18, lead time 19d); Beta (custo R$ 40,67, lead time 17d).
- **SKU00071 — Produto 71**: ruptura estimada em 2026-12-09. Cobertura de 8.2 dia(s), menor que o lead time do fornecedor (13 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,8/dia, tendência de alta (1,34x), previsão 9,2/dia.
  - Fornecedores disponíveis: Beta (custo R$ 17,28, lead time 23d); Alfa (custo R$ 20,68, lead time 13d).
- **SKU00073 — Produto 73**: ruptura estimada em 2026-12-09. Cobertura de 8.2 dia(s), menor que o lead time do fornecedor (10 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,4/dia, tendência de queda (0,87x), previsão 4,6/dia.
  - Fornecedores disponíveis: Beta (custo R$ 38,62, lead time 21d); Alfa (custo R$ 79,27, lead time 10d).
- **SKU00099 — Produto 99**: ruptura estimada em 2026-12-10. Cobertura de 9.1 dia(s), menor que o lead time do fornecedor (11 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,0/dia, tendência de queda (0,74x), previsão 4,5/dia.
  - Fornecedores disponíveis: Beta (custo R$ 7,22, lead time 11d); Alfa (custo R$ 43,60, lead time 16d).
- **SKU00328 — Produto 328**: ruptura estimada em 2026-12-10. Cobertura de 9.9 dia(s), menor que o lead time do fornecedor (16 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,9/dia, tendência de queda (0,50x), previsão 2,9/dia.
  - Fornecedores disponíveis: Beta (custo R$ 39,57, lead time 17d); Alfa (custo R$ 73,15, lead time 16d).
- **SKU00255 — Produto 255**: ruptura estimada em 2026-12-11. Cobertura de 10.5 dia(s), menor que o lead time do fornecedor (12 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,5/dia, tendência de queda (0,87x), previsão 4,8/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 33,55, lead time 12d); Beta (custo R$ 48,86, lead time 25d).
- **SKU00468 — Produto 468**: ruptura estimada em 2026-12-11. Cobertura de 10.5 dia(s), menor que o lead time do fornecedor (13 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 4,4/dia, tendência de alta (1,28x), previsão 5,6/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 19,47, lead time 13d); Beta (custo R$ 33,89, lead time 27d).
- **SKU00008 — Produto 8**: ruptura estimada em 2026-12-14. Cobertura de 13.0 dia(s), menor que o lead time do fornecedor (21 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 5,8/dia, tendência de queda (0,50x), previsão 2,9/dia.
  - Fornecedores disponíveis: Alfa (custo R$ 23,70, lead time 27d); Beta (custo R$ 36,22, lead time 21d).
- **SKU00168 — Produto 168**: ruptura estimada em 2026-12-16. Cobertura de 15.1 dia(s), menor que o lead time do fornecedor (18 dias) — risco de ruptura antes da chegada de um novo pedido. demanda base 6,0/dia, tendência de alta (1,47x), previsão 8,8/dia.
  - Fornecedores disponíveis: Beta (custo R$ 23,99, lead time 18d); Alfa (custo R$ 45,68, lead time 23d).

## Capital Parado (Excesso de Estoque)

_Itens sem giro recente, com estoque muito acima do normal — dinheiro parado que poderia estar em outro lugar._

| SKU | Produto | Estoque Atual | Capital Parado |
|---|---|---|---|
| SKU00400 | Produto 400 | 399 | R$ 24.622,29 |
| SKU00034 | Produto 34 | 355 | R$ 24.420,45 |
| SKU00447 | Produto 447 | 382 | R$ 23.794,78 |
| SKU00080 | Produto 80 | 376 | R$ 23.556,40 |
| SKU00264 | Produto 264 | 395 | R$ 21.792,15 |
| SKU00023 | Produto 23 | 370 | R$ 18.326,10 |
| SKU00465 | Produto 465 | 386 | R$ 17.366,14 |
| SKU00403 | Produto 403 | 388 | R$ 17.269,88 |
| SKU00070 | Produto 70 | 318 | R$ 16.876,26 |
| SKU00063 | Produto 63 | 387 | R$ 16.551,99 |
| SKU00152 | Produto 152 | 367 | R$ 16.067,26 |
| SKU00361 | Produto 361 | 356 | R$ 15.745,88 |
| SKU00292 | Produto 292 | 381 | R$ 15.704,82 |
| SKU00382 | Produto 382 | 379 | R$ 15.186,53 |
| SKU00018 | Produto 18 | 335 | R$ 15.128,60 |
| SKU00490 | Produto 490 | 373 | R$ 14.602,95 |
| SKU00437 | Produto 437 | 371 | R$ 14.276,08 |
| SKU00194 | Produto 194 | 383 | R$ 12.439,84 |
| SKU00148 | Produto 148 | 328 | R$ 11.676,80 |
| SKU00207 | Produto 207 | 387 | R$ 11.633,22 |
| SKU00408 | Produto 408 | 373 | R$ 11.115,40 |
| SKU00106 | Produto 106 | 312 | R$ 10.742,16 |
| SKU00303 | Produto 303 | 358 | R$ 10.403,48 |
| SKU00440 | Produto 440 | 389 | R$ 10.304,61 |
| SKU00091 | Produto 91 | 321 | R$ 9.947,79 |
| SKU00339 | Produto 339 | 381 | R$ 9.464,04 |
| SKU00134 | Produto 134 | 317 | R$ 9.154,96 |
| SKU00199 | Produto 199 | 384 | R$ 9.024,00 |
| SKU00144 | Produto 144 | 397 | R$ 8.872,95 |
| SKU00492 | Produto 492 | 301 | R$ 8.608,60 |
| SKU00354 | Produto 354 | 387 | R$ 8.541,09 |
| SKU00401 | Produto 401 | 310 | R$ 8.221,20 |
| SKU00416 | Produto 416 | 387 | R$ 7.821,27 |
| SKU00201 | Produto 201 | 363 | R$ 7.328,97 |
| SKU00498 | Produto 498 | 370 | R$ 7.314,90 |
| SKU00150 | Produto 150 | 342 | R$ 6.829,74 |
| SKU00318 | Produto 318 | 375 | R$ 6.802,50 |
| SKU00478 | Produto 478 | 265 | R$ 6.699,20 |
| SKU00395 | Produto 395 | 349 | R$ 6.480,93 |
| SKU00212 | Produto 212 | 315 | R$ 5.537,70 |
| SKU00048 | Produto 48 | 271 | R$ 5.279,08 |
| SKU00178 | Produto 178 | 360 | R$ 5.191,20 |
| SKU00415 | Produto 415 | 271 | R$ 4.986,40 |
| SKU00462 | Produto 462 | 299 | R$ 4.428,19 |
| SKU00491 | Produto 491 | 347 | R$ 4.018,26 |
| SKU00335 | Produto 335 | 323 | R$ 3.020,05 |
| SKU00074 | Produto 74 | 274 | R$ 3.014,00 |
| SKU00469 | Produto 469 | 373 | R$ 2.569,97 |
| SKU00140 | Produto 140 | 393 | R$ 2.452,32 |
| SKU00450 | Produto 450 | 384 | R$ 2.388,48 |

## Alertas

- **SKU00464** (A): Nenhum fornecedor chega antes da ruptura (estoque para 0 dias). O mais rápido, Alfa, leva 15 dias: falta de cerca de 15 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00103** (A): Nenhum fornecedor chega antes da ruptura (estoque para 0 dias). O mais rápido, Beta, leva 21 dias: falta de cerca de 21 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00302** (A): Nenhum fornecedor chega antes da ruptura (estoque para 1 dias). O mais rápido, Beta, leva 13 dias: falta de cerca de 12 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00414** (A): Nenhum fornecedor chega antes da ruptura (estoque para 1 dias). O mais rápido, Beta, leva 16 dias: falta de cerca de 15 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00368** (A): Nenhum fornecedor chega antes da ruptura (estoque para 1 dias). O mais rápido, Beta, leva 20 dias: falta de cerca de 19 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00453** (A): Nenhum fornecedor chega antes da ruptura (estoque para 1 dias). O mais rápido, Beta, leva 18 dias: falta de cerca de 17 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00271** (A): Nenhum fornecedor chega antes da ruptura (estoque para 2 dias). O mais rápido, Alfa, leva 6 dias: falta de cerca de 4 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00384** (A): Nenhum fornecedor chega antes da ruptura (estoque para 2 dias). O mais rápido, Beta, leva 21 dias: falta de cerca de 19 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00169** (A): Nenhum fornecedor chega antes da ruptura (estoque para 2 dias). O mais rápido, Beta, leva 14 dias: falta de cerca de 12 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00396** (A): Nenhum fornecedor chega antes da ruptura (estoque para 2 dias). O mais rápido, Alfa, leva 15 dias: falta de cerca de 13 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00428** (A): Nenhum fornecedor chega antes da ruptura (estoque para 2 dias). O mais rápido, Alfa, leva 20 dias: falta de cerca de 18 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00327** (A): Nenhum fornecedor chega antes da ruptura (estoque para 2 dias). O mais rápido, Beta, leva 20 dias: falta de cerca de 18 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00249** (A): Nenhum fornecedor chega antes da ruptura (estoque para 3 dias). O mais rápido, Beta, leva 25 dias: falta de cerca de 22 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00149** (A): Nenhum fornecedor chega antes da ruptura (estoque para 3 dias). O mais rápido, Beta, leva 16 dias: falta de cerca de 13 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00351** (A): Nenhum fornecedor chega antes da ruptura (estoque para 3 dias). O mais rápido, Alfa, leva 5 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00386** (A): Nenhum fornecedor chega antes da ruptura (estoque para 4 dias). O mais rápido, Alfa, leva 21 dias: falta de cerca de 17 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00216** (A): Nenhum fornecedor chega antes da ruptura (estoque para 4 dias). O mais rápido, Alfa, leva 12 dias: falta de cerca de 8 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00279** (A): Nenhum fornecedor chega antes da ruptura (estoque para 4 dias). O mais rápido, Beta, leva 19 dias: falta de cerca de 15 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00278** (A): Nenhum fornecedor chega antes da ruptura (estoque para 4 dias). O mais rápido, Beta, leva 19 dias: falta de cerca de 15 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00000** (A): Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Alfa, leva 7 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00245** (A): Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Alfa, leva 13 dias: falta de cerca de 8 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00017** (A): Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Alfa, leva 10 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00217** (A): Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Beta, leva 10 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00068** (A): Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Beta, leva 21 dias: falta de cerca de 16 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00126** (A): Nenhum fornecedor chega antes da ruptura (estoque para 6 dias). O mais rápido, Beta, leva 23 dias: falta de cerca de 17 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00006** (A): Nenhum fornecedor chega antes da ruptura (estoque para 6 dias). O mais rápido, Alfa, leva 17 dias: falta de cerca de 11 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00430** (A): Nenhum fornecedor chega antes da ruptura (estoque para 6 dias). O mais rápido, Beta, leva 8 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00009** (A): Nenhum fornecedor chega antes da ruptura (estoque para 6 dias). O mais rápido, Alfa, leva 12 dias: falta de cerca de 6 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00117** (A): Nenhum fornecedor chega antes da ruptura (estoque para 6 dias). O mais rápido, Alfa, leva 15 dias: falta de cerca de 9 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00257** (A): Nenhum fornecedor chega antes da ruptura (estoque para 6 dias). O mais rápido, Beta, leva 19 dias: falta de cerca de 13 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00358** (A): Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Alfa, leva 9 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00435** (A): Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Alfa, leva 16 dias: falta de cerca de 9 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00321** (A): Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Alfa, leva 8 dias: falta de cerca de 1 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00086** (A): Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Beta, leva 9 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00479** (A): Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Beta, leva 23 dias: falta de cerca de 16 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00156** (A): Nenhum fornecedor chega antes da ruptura (estoque para 8 dias). O mais rápido, Beta, leva 20 dias: falta de cerca de 12 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00407** (A): Nenhum fornecedor chega antes da ruptura (estoque para 8 dias). O mais rápido, Beta, leva 9 dias: falta de cerca de 1 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00385** (A): Nenhum fornecedor chega antes da ruptura (estoque para 8 dias). O mais rápido, Beta, leva 23 dias: falta de cerca de 15 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00466** (A): Nenhum fornecedor chega antes da ruptura (estoque para 8 dias). O mais rápido, Alfa, leva 13 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00442** (A): Nenhum fornecedor chega antes da ruptura (estoque para 8 dias). O mais rápido, Beta, leva 13 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00312** (A): Nenhum fornecedor chega antes da ruptura (estoque para 9 dias). O mais rápido, Alfa, leva 12 dias: falta de cerca de 3 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00195** (A): Nenhum fornecedor chega antes da ruptura (estoque para 9 dias). O mais rápido, Beta, leva 19 dias: falta de cerca de 10 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00240** (A): Nenhum fornecedor chega antes da ruptura (estoque para 9 dias). O mais rápido, Alfa, leva 11 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00459** (A): Nenhum fornecedor chega antes da ruptura (estoque para 9 dias). O mais rápido, Beta, leva 12 dias: falta de cerca de 3 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00411** (A): Nenhum fornecedor chega antes da ruptura (estoque para 10 dias). O mais rápido, Beta, leva 11 dias: falta de cerca de 1 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00167** (A): Nenhum fornecedor chega antes da ruptura (estoque para 10 dias). O mais rápido, Beta, leva 15 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00456** (A): Nenhum fornecedor chega antes da ruptura (estoque para 10 dias). O mais rápido, Alfa, leva 26 dias: falta de cerca de 16 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00177** (A): Nenhum fornecedor chega antes da ruptura (estoque para 10 dias). O mais rápido, Alfa, leva 12 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00305** (A): Nenhum fornecedor chega antes da ruptura (estoque para 10 dias). O mais rápido, Alfa, leva 22 dias: falta de cerca de 12 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00261** (A): Nenhum fornecedor chega antes da ruptura (estoque para 10 dias). O mais rápido, Beta, leva 18 dias: falta de cerca de 8 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00362** (A): Nenhum fornecedor chega antes da ruptura (estoque para 11 dias). O mais rápido, Alfa, leva 16 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00325** (A): Nenhum fornecedor chega antes da ruptura (estoque para 11 dias). O mais rápido, Alfa, leva 14 dias: falta de cerca de 3 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00252** (A): Nenhum fornecedor chega antes da ruptura (estoque para 11 dias). O mais rápido, Beta, leva 16 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00101** (A): Nenhum fornecedor chega antes da ruptura (estoque para 12 dias). O mais rápido, Alfa, leva 15 dias: falta de cerca de 3 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00258** (A): Nenhum fornecedor chega antes da ruptura (estoque para 12 dias). O mais rápido, Beta, leva 14 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00397** (A): Nenhum fornecedor chega antes da ruptura (estoque para 12 dias). O mais rápido, Alfa, leva 14 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00425** (A): Nenhum fornecedor chega antes da ruptura (estoque para 13 dias). O mais rápido, Alfa, leva 17 dias: falta de cerca de 4 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00383** (A): Nenhum fornecedor chega antes da ruptura (estoque para 13 dias). O mais rápido, Beta, leva 23 dias: falta de cerca de 10 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00205** (A): Nenhum fornecedor chega antes da ruptura (estoque para 13 dias). O mais rápido, Beta, leva 14 dias: falta de cerca de 1 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00313** (A): Nenhum fornecedor chega antes da ruptura (estoque para 14 dias). O mais rápido, Beta, leva 20 dias: falta de cerca de 6 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00485** (A): Nenhum fornecedor chega antes da ruptura (estoque para 14 dias). O mais rápido, Beta, leva 14 dias: falta de cerca de 0 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00096** (A): Nenhum fornecedor chega antes da ruptura (estoque para 15 dias). O mais rápido, Alfa, leva 28 dias: falta de cerca de 13 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00210** (A): Nenhum fornecedor chega antes da ruptura (estoque para 16 dias). O mais rápido, Beta, leva 20 dias: falta de cerca de 4 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00087** (A): Nenhum fornecedor chega antes da ruptura (estoque para 16 dias). O mais rápido, Alfa, leva 22 dias: falta de cerca de 6 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00418** (A): Nenhum fornecedor chega antes da ruptura (estoque para 16 dias). O mais rápido, Beta, leva 23 dias: falta de cerca de 7 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00022** (A): Nenhum fornecedor chega antes da ruptura (estoque para 16 dias). O mais rápido, Alfa, leva 19 dias: falta de cerca de 3 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00398** (A): Nenhum fornecedor chega antes da ruptura (estoque para 16 dias). O mais rápido, Beta, leva 29 dias: falta de cerca de 13 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00341** (A): Nenhum fornecedor chega antes da ruptura (estoque para 18 dias). O mais rápido, Beta, leva 21 dias: falta de cerca de 3 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00446** (A): Nenhum fornecedor chega antes da ruptura (estoque para 18 dias). O mais rápido, Alfa, leva 23 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00308** (A): Nenhum fornecedor chega antes da ruptura (estoque para 20 dias). O mais rápido, Beta, leva 22 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00029** (A): Nenhum fornecedor chega antes da ruptura (estoque para 22 dias). O mais rápido, Beta, leva 23 dias: falta de cerca de 1 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00409** (B): Nenhum fornecedor chega antes da ruptura (estoque para 1 dias). O mais rápido, Alfa, leva 18 dias: falta de cerca de 17 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00299** (B): Nenhum fornecedor chega antes da ruptura (estoque para 1 dias). O mais rápido, Alfa, leva 14 dias: falta de cerca de 13 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00116** (B): Nenhum fornecedor chega antes da ruptura (estoque para 2 dias). O mais rápido, Beta, leva 9 dias: falta de cerca de 7 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00146** (B): Nenhum fornecedor chega antes da ruptura (estoque para 3 dias). O mais rápido, Beta, leva 11 dias: falta de cerca de 8 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00055** (B): Nenhum fornecedor chega antes da ruptura (estoque para 3 dias). O mais rápido, Beta, leva 8 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00044** (B): Nenhum fornecedor chega antes da ruptura (estoque para 4 dias). O mais rápido, Beta, leva 11 dias: falta de cerca de 7 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00438** (B): Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Beta, leva 9 dias: falta de cerca de 4 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00364** (B): Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Alfa, leva 10 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00197** (B): Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Alfa, leva 16 dias: falta de cerca de 11 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00496** (B): Nenhum fornecedor chega antes da ruptura (estoque para 6 dias). O mais rápido, Beta, leva 17 dias: falta de cerca de 11 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00032** (B): Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Beta, leva 9 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00272** (B): Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Beta, leva 7 dias: falta de cerca de 0 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00208** (B): Nenhum fornecedor chega antes da ruptura (estoque para 14 dias). O mais rápido, Beta, leva 28 dias: falta de cerca de 14 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00412** (B): Nenhum fornecedor chega antes da ruptura (estoque para 15 dias). O mais rápido, Alfa, leva 22 dias: falta de cerca de 7 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00494** (B): Nenhum fornecedor chega antes da ruptura (estoque para 15 dias). O mais rápido, Alfa, leva 16 dias: falta de cerca de 1 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00188** (B): Nenhum fornecedor chega antes da ruptura (estoque para 18 dias). O mais rápido, Alfa, leva 24 dias: falta de cerca de 6 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00223** (B): Nenhum fornecedor chega antes da ruptura (estoque para 18 dias). O mais rápido, Alfa, leva 22 dias: falta de cerca de 4 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00380** (C): Nenhum fornecedor chega antes da ruptura (estoque para 0 dias). O mais rápido, Beta, leva 5 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00477** (C): Nenhum fornecedor chega antes da ruptura (estoque para 1 dias). O mais rápido, Beta, leva 21 dias: falta de cerca de 20 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00232** (C): Nenhum fornecedor chega antes da ruptura (estoque para 2 dias). O mais rápido, Alfa, leva 15 dias: falta de cerca de 13 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00137** (C): Nenhum fornecedor chega antes da ruptura (estoque para 2 dias). O mais rápido, Beta, leva 12 dias: falta de cerca de 10 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00035** (C): Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Beta, leva 16 dias: falta de cerca de 11 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00132** (C): Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Beta, leva 12 dias: falta de cerca de 7 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00242** (C): Nenhum fornecedor chega antes da ruptura (estoque para 6 dias). O mais rápido, Beta, leva 14 dias: falta de cerca de 8 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00170** (C): Nenhum fornecedor chega antes da ruptura (estoque para 6 dias). O mais rápido, Alfa, leva 23 dias: falta de cerca de 17 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00417** (C): Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Alfa, leva 9 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00309** (C): Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Beta, leva 17 dias: falta de cerca de 10 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00071** (C): Nenhum fornecedor chega antes da ruptura (estoque para 8 dias). O mais rápido, Alfa, leva 13 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00073** (C): Nenhum fornecedor chega antes da ruptura (estoque para 8 dias). O mais rápido, Alfa, leva 10 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00099** (C): Nenhum fornecedor chega antes da ruptura (estoque para 9 dias). O mais rápido, Beta, leva 11 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00328** (C): Nenhum fornecedor chega antes da ruptura (estoque para 10 dias). O mais rápido, Alfa, leva 16 dias: falta de cerca de 6 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00255** (C): Nenhum fornecedor chega antes da ruptura (estoque para 10 dias). O mais rápido, Alfa, leva 12 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00468** (C): Nenhum fornecedor chega antes da ruptura (estoque para 11 dias). O mais rápido, Alfa, leva 13 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00008** (C): Nenhum fornecedor chega antes da ruptura (estoque para 13 dias). O mais rápido, Beta, leva 21 dias: falta de cerca de 8 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **SKU00168** (C): Nenhum fornecedor chega antes da ruptura (estoque para 15 dias). O mais rápido, Beta, leva 18 dias: falta de cerca de 3 dias é provável. Negocie prazo ou busque fornecedor alternativo.

## Rastreabilidade das Sugestões

_De onde vem cada quantidade: dados usados, regra aplicada e escolha do fornecedor._

### SKU00464 — Produto 464
- **Dados usados:** venda média 5,17/dia (últimos 30 dias); previsão usada 5,17/dia; disponível 2; em trânsito 0; lead time 15 dias; segurança 30 (calculado_estatistico); pedido mínimo 35; caixa com 1.
- **Regra aplicada:** Posição de estoque 2 (disponível 2 + em trânsito 0) no ou abaixo do ponto de pedido 107,5 (= 5,17/dia × 15 dias de lead time + 30 de segurança): comprar. Necessidade = 5,17/dia × 30 dias + 30 de segurança − 2 = 183; pedido mínimo 35 → 183; caixa com 1 → 183 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 79,46/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 0 dias). O mais rápido, Alfa, leva 15 dias: falta de cerca de 15 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 17 dias, depois da ruptura prevista em 0 dias).

### SKU00103 — Produto 103
- **Dados usados:** venda média 4,50/dia (últimos 30 dias); previsão usada 4,50/dia; disponível 2; em trânsito 0; lead time 21 dias; segurança 29 (calculado_estatistico); pedido mínimo 17; caixa com 1.
- **Regra aplicada:** Posição de estoque 2 (disponível 2 + em trânsito 0) no ou abaixo do ponto de pedido 123,5 (= 4,5/dia × 21 dias de lead time + 29 de segurança): comprar. Necessidade = 4,5/dia × 30 dias + 29 de segurança − 2 = 162; pedido mínimo 17 → 162; caixa com 1 → 162 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 58,82/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 0 dias). O mais rápido, Beta, leva 21 dias: falta de cerca de 21 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 26 dias, depois da ruptura prevista em 0 dias).

### SKU00302 — Produto 302
- **Dados usados:** venda média 3,87/dia (últimos 30 dias); previsão usada 3,87/dia; disponível 3; em trânsito 0; lead time 13 dias; segurança 25 (calculado_estatistico); pedido mínimo 38; caixa com 1.
- **Regra aplicada:** Posição de estoque 3 (disponível 3 + em trânsito 0) no ou abaixo do ponto de pedido 75,3 (= 3,87/dia × 13 dias de lead time + 25 de segurança): comprar. Necessidade = 3,87/dia × 30 dias + 25 de segurança − 3 = 138; pedido mínimo 38 → 138; caixa com 1 → 138 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 45,54/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 1 dias). O mais rápido, Beta, leva 13 dias: falta de cerca de 12 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 20 dias, depois da ruptura prevista em 1 dias).

### SKU00414 — Produto 414
- **Dados usados:** venda média 5,23/dia (últimos 30 dias); previsão usada 5,75/dia; disponível 7; em trânsito 0; lead time 16 dias; segurança 31 (calculado_estatistico); pedido mínimo 40; caixa com 1.
- **Regra aplicada:** Posição de estoque 7 (disponível 7 + em trânsito 0) no ou abaixo do ponto de pedido 122,9 (= 5,75/dia × 16 dias de lead time + 31 de segurança): comprar. Necessidade = 5,75/dia × 30 dias + 31 de segurança − 7 = 196,4; pedido mínimo 40 → 197; caixa com 1 → 197 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 71,98/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 1 dias). O mais rápido, Beta, leva 16 dias: falta de cerca de 15 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 21 dias, depois da ruptura prevista em 1 dias).

### SKU00368 — Produto 368
- **Dados usados:** venda média 6,50/dia (últimos 30 dias); previsão usada 6,56/dia; disponível 8; em trânsito 0; lead time 20 dias; segurança 35 (calculado_estatistico); pedido mínimo 25; caixa com 1.
- **Regra aplicada:** Posição de estoque 8 (disponível 8 + em trânsito 0) no ou abaixo do ponto de pedido 166,1 (= 6,56/dia × 20 dias de lead time + 35 de segurança): comprar. Necessidade = 6,56/dia × 30 dias + 35 de segurança − 8 = 223,7; pedido mínimo 25 → 224; caixa com 1 → 224 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 9,14/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 1 dias). O mais rápido, Beta, leva 20 dias: falta de cerca de 19 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 27 dias, depois da ruptura prevista em 1 dias).

### SKU00453 — Produto 453
- **Dados usados:** venda média 5,13/dia (últimos 30 dias); previsão usada 6,28/dia; disponível 9; em trânsito 0; lead time 18 dias; segurança 30 (calculado_estatistico); pedido mínimo 21; caixa com 1.
- **Regra aplicada:** Posição de estoque 9 (disponível 9 + em trânsito 0) no ou abaixo do ponto de pedido 143 (= 6,28/dia × 18 dias de lead time + 30 de segurança): comprar. Necessidade = 6,28/dia × 30 dias + 30 de segurança − 9 = 209,3; pedido mínimo 21 → 210; caixa com 1 → 210 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 74,76/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 1 dias). O mais rápido, Beta, leva 18 dias: falta de cerca de 17 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 24 dias, depois da ruptura prevista em 1 dias).

### SKU00271 — Produto 271
- **Dados usados:** venda média 5,60/dia (últimos 30 dias); previsão usada 5,60/dia; disponível 9; em trânsito 0; lead time 6 dias; segurança 21 (calculado_estatistico); pedido mínimo 48; caixa com 1.
- **Regra aplicada:** Posição de estoque 9 (disponível 9 + em trânsito 0) no ou abaixo do ponto de pedido 54,6 (= 5,6/dia × 6 dias de lead time + 21 de segurança): comprar. Necessidade = 5,6/dia × 30 dias + 21 de segurança − 9 = 180; pedido mínimo 48 → 180; caixa com 1 → 180 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 69,17/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 2 dias). O mais rápido, Alfa, leva 6 dias: falta de cerca de 4 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 26 dias, depois da ruptura prevista em 2 dias).

### SKU00384 — Produto 384
- **Dados usados:** venda média 7,07/dia (últimos 30 dias); previsão usada 7,38/dia; disponível 12; em trânsito 0; lead time 21 dias; segurança 35 (calculado_estatistico); pedido mínimo 42; caixa com 1.
- **Regra aplicada:** Posição de estoque 12 (disponível 12 + em trânsito 0) no ou abaixo do ponto de pedido 189,9 (= 7,38/dia × 21 dias de lead time + 35 de segurança): comprar. Necessidade = 7,38/dia × 30 dias + 35 de segurança − 12 = 244,3; pedido mínimo 42 → 245; caixa com 1 → 245 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 10,83/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 2 dias). O mais rápido, Beta, leva 21 dias: falta de cerca de 19 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 22 dias, depois da ruptura prevista em 2 dias).

### SKU00169 — Produto 169
- **Dados usados:** venda média 5,30/dia (últimos 30 dias); previsão usada 5,36/dia; disponível 9; em trânsito 0; lead time 14 dias; segurança 27 (calculado_estatistico); pedido mínimo 29; caixa com 1.
- **Regra aplicada:** Posição de estoque 9 (disponível 9 + em trânsito 0) no ou abaixo do ponto de pedido 102 (= 5,36/dia × 14 dias de lead time + 27 de segurança): comprar. Necessidade = 5,36/dia × 30 dias + 27 de segurança − 9 = 178,8; pedido mínimo 29 → 179; caixa com 1 → 179 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 60,13/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 2 dias). O mais rápido, Beta, leva 14 dias: falta de cerca de 12 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 16 dias, depois da ruptura prevista em 2 dias).

### SKU00396 — Produto 396
- **Dados usados:** venda média 8,30/dia (últimos 30 dias); previsão usada 9,90/dia; disponível 17; em trânsito 0; lead time 15 dias; segurança 33 (calculado_estatistico); pedido mínimo 11; caixa com 1.
- **Regra aplicada:** Posição de estoque 17 (disponível 17 + em trânsito 0) no ou abaixo do ponto de pedido 181,5 (= 9,9/dia × 15 dias de lead time + 33 de segurança): comprar. Necessidade = 9,9/dia × 30 dias + 33 de segurança − 17 = 313; pedido mínimo 11 → 313; caixa com 1 → 313 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 12,14/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 2 dias). O mais rápido, Alfa, leva 15 dias: falta de cerca de 13 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 19 dias, depois da ruptura prevista em 2 dias).

### SKU00428 — Produto 428
- **Dados usados:** venda média 5,47/dia (últimos 30 dias); previsão usada 5,47/dia; disponível 10; em trânsito 0; lead time 20 dias; segurança 32 (calculado_estatistico); pedido mínimo 29; caixa com 1.
- **Regra aplicada:** Posição de estoque 10 (disponível 10 + em trânsito 0) no ou abaixo do ponto de pedido 141,3 (= 5,47/dia × 20 dias de lead time + 32 de segurança): comprar. Necessidade = 5,47/dia × 30 dias + 32 de segurança − 10 = 186; pedido mínimo 29 → 186; caixa com 1 → 186 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 16,52/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 2 dias). O mais rápido, Alfa, leva 20 dias: falta de cerca de 18 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 21 dias, depois da ruptura prevista em 2 dias).

### SKU00327 — Produto 327
- **Dados usados:** venda média 4,90/dia (últimos 30 dias); previsão usada 5,70/dia; disponível 14; em trânsito 0; lead time 20 dias; segurança 33 (calculado_estatistico); pedido mínimo 49; caixa com 1.
- **Regra aplicada:** Posição de estoque 14 (disponível 14 + em trânsito 0) no ou abaixo do ponto de pedido 147 (= 5,7/dia × 20 dias de lead time + 33 de segurança): comprar. Necessidade = 5,7/dia × 30 dias + 33 de segurança − 14 = 190; pedido mínimo 49 → 191; caixa com 1 → 191 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 51,01/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 2 dias). O mais rápido, Beta, leva 20 dias: falta de cerca de 18 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 20 dias, depois da ruptura prevista em 2 dias).

### SKU00249 — Produto 249
- **Dados usados:** venda média 5,17/dia (últimos 30 dias); previsão usada 5,17/dia; disponível 16; em trânsito 0; lead time 25 dias; segurança 38 (calculado_estatistico); pedido mínimo 44; caixa com 1.
- **Regra aplicada:** Posição de estoque 16 (disponível 16 + em trânsito 0) no ou abaixo do ponto de pedido 167,2 (= 5,17/dia × 25 dias de lead time + 38 de segurança): comprar. Necessidade = 5,17/dia × 30 dias + 38 de segurança − 16 = 177; pedido mínimo 44 → 177; caixa com 1 → 177 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 74,72/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 3 dias). O mais rápido, Beta, leva 25 dias: falta de cerca de 22 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 28 dias, depois da ruptura prevista em 3 dias).

### SKU00149 — Produto 149
- **Dados usados:** venda média 7,20/dia (últimos 30 dias); previsão usada 7,20/dia; disponível 23; em trânsito 0; lead time 16 dias; segurança 34 (calculado_estatistico); pedido mínimo 8; caixa com 1.
- **Regra aplicada:** Posição de estoque 23 (disponível 23 + em trânsito 0) no ou abaixo do ponto de pedido 149,2 (= 7,2/dia × 16 dias de lead time + 34 de segurança): comprar. Necessidade = 7,2/dia × 30 dias + 34 de segurança − 23 = 227; pedido mínimo 8 → 227; caixa com 1 → 227 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 77,12/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 3 dias). O mais rápido, Beta, leva 16 dias: falta de cerca de 13 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 21 dias, depois da ruptura prevista em 3 dias).

### SKU00351 — Produto 351
- **Dados usados:** venda média 5,20/dia (últimos 30 dias); previsão usada 5,27/dia; disponível 17; em trânsito 0; lead time 5 dias; segurança 16 (calculado_estatistico); pedido mínimo 47; caixa com 1.
- **Regra aplicada:** Posição de estoque 17 (disponível 17 + em trânsito 0) no ou abaixo do ponto de pedido 42,4 (= 5,27/dia × 5 dias de lead time + 16 de segurança): comprar. Necessidade = 5,27/dia × 30 dias + 16 de segurança − 17 = 157,2; pedido mínimo 47 → 158; caixa com 1 → 158 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 35,15/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 3 dias). O mais rápido, Alfa, leva 5 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 28 dias, depois da ruptura prevista em 3 dias).

### SKU00386 — Produto 386
- **Dados usados:** venda média 6,67/dia (últimos 30 dias); previsão usada 7,65/dia; disponível 27; em trânsito 0; lead time 21 dias; segurança 33 (calculado_estatistico); pedido mínimo 45; caixa com 1.
- **Regra aplicada:** Posição de estoque 27 (disponível 27 + em trânsito 0) no ou abaixo do ponto de pedido 193,7 (= 7,65/dia × 21 dias de lead time + 33 de segurança): comprar. Necessidade = 7,65/dia × 30 dias + 33 de segurança − 27 = 235,6; pedido mínimo 45 → 236; caixa com 1 → 236 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 27,13/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 4 dias). O mais rápido, Alfa, leva 21 dias: falta de cerca de 17 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 29 dias, depois da ruptura prevista em 4 dias).

### SKU00216 — Produto 216
- **Dados usados:** venda média 7,43/dia (últimos 30 dias); previsão usada 8,66/dia; disponível 31; em trânsito 0; lead time 12 dias; segurança 31 (calculado_estatistico); pedido mínimo 49; caixa com 1.
- **Regra aplicada:** Posição de estoque 31 (disponível 31 + em trânsito 0) no ou abaixo do ponto de pedido 134,9 (= 8,66/dia × 12 dias de lead time + 31 de segurança): comprar. Necessidade = 8,66/dia × 30 dias + 31 de segurança − 31 = 259,7; pedido mínimo 49 → 260; caixa com 1 → 260 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 10,22/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 4 dias). O mais rápido, Alfa, leva 12 dias: falta de cerca de 8 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 28 dias, depois da ruptura prevista em 4 dias).

### SKU00279 — Produto 279
- **Dados usados:** venda média 7,57/dia (últimos 30 dias); previsão usada 8,60/dia; disponível 33; em trânsito 0; lead time 19 dias; segurança 37 (calculado_estatistico); pedido mínimo 10; caixa com 1.
- **Regra aplicada:** Posição de estoque 33 (disponível 33 + em trânsito 0) no ou abaixo do ponto de pedido 200,3 (= 8,6/dia × 19 dias de lead time + 37 de segurança): comprar. Necessidade = 8,6/dia × 30 dias + 37 de segurança − 33 = 261,9; pedido mínimo 10 → 262; caixa com 1 → 262 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 30,81/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 4 dias). O mais rápido, Beta, leva 19 dias: falta de cerca de 15 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 28 dias, depois da ruptura prevista em 4 dias).

### SKU00278 — Produto 278
- **Dados usados:** venda média 5,70/dia (últimos 30 dias); previsão usada 5,70/dia; disponível 25; em trânsito 0; lead time 19 dias; segurança 34 (calculado_estatistico); pedido mínimo 23; caixa com 1.
- **Regra aplicada:** Posição de estoque 25 (disponível 25 + em trânsito 0) no ou abaixo do ponto de pedido 142,3 (= 5,7/dia × 19 dias de lead time + 34 de segurança): comprar. Necessidade = 5,7/dia × 30 dias + 34 de segurança − 25 = 180; pedido mínimo 23 → 180; caixa com 1 → 180 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 44,17/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 4 dias). O mais rápido, Beta, leva 19 dias: falta de cerca de 15 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 24 dias, depois da ruptura prevista em 4 dias).

### SKU00000 — Produto 0
- **Dados usados:** venda média 7,60/dia (últimos 30 dias); previsão usada 7,62/dia; disponível 35; em trânsito 0; lead time 7 dias; segurança 21 (calculado_estatistico); pedido mínimo 32; caixa com 1.
- **Regra aplicada:** Posição de estoque 35 (disponível 35 + em trânsito 0) no ou abaixo do ponto de pedido 74,4 (= 7,62/dia × 7 dias de lead time + 21 de segurança): comprar. Necessidade = 7,62/dia × 30 dias + 21 de segurança − 35 = 214,7; pedido mínimo 32 → 215; caixa com 1 → 215 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 70,06/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Alfa, leva 7 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 11 dias, depois da ruptura prevista em 5 dias).

### SKU00245 — Produto 245
- **Dados usados:** venda média 7,07/dia (últimos 30 dias); previsão usada 7,07/dia; disponível 33; em trânsito 0; lead time 13 dias; segurança 31 (calculado_estatistico); pedido mínimo 11; caixa com 1.
- **Regra aplicada:** Posição de estoque 33 (disponível 33 + em trânsito 0) no ou abaixo do ponto de pedido 122,9 (= 7,07/dia × 13 dias de lead time + 31 de segurança): comprar. Necessidade = 7,07/dia × 30 dias + 31 de segurança − 33 = 210; pedido mínimo 11 → 210; caixa com 1 → 210 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 48,93/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Alfa, leva 13 dias: falta de cerca de 8 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 16 dias, depois da ruptura prevista em 5 dias).

### SKU00017 — Produto 17
- **Dados usados:** venda média 8,10/dia (últimos 30 dias); previsão usada 10,12/dia; disponível 51; em trânsito 0; lead time 10 dias; segurança 25 (calculado_estatistico); pedido mínimo 15; caixa com 1.
- **Regra aplicada:** Posição de estoque 51 (disponível 51 + em trânsito 0) no ou abaixo do ponto de pedido 126,2 (= 10,12/dia × 10 dias de lead time + 25 de segurança): comprar. Necessidade = 10,12/dia × 30 dias + 25 de segurança − 51 = 277,8; pedido mínimo 15 → 278; caixa com 1 → 278 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 76,16/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Alfa, leva 10 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 21 dias, depois da ruptura prevista em 5 dias).

### SKU00217 — Produto 217
- **Dados usados:** venda média 5,63/dia (últimos 30 dias); previsão usada 6,96/dia; disponível 38; em trânsito 0; lead time 10 dias; segurança 23 (calculado_estatistico); pedido mínimo 33; caixa com 1.
- **Regra aplicada:** Posição de estoque 38 (disponível 38 + em trânsito 0) no ou abaixo do ponto de pedido 92,6 (= 6,96/dia × 10 dias de lead time + 23 de segurança): comprar. Necessidade = 6,96/dia × 30 dias + 23 de segurança − 38 = 193,9; pedido mínimo 33 → 194; caixa com 1 → 194 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 13,39/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Beta, leva 10 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 11 dias, depois da ruptura prevista em 5 dias).

### SKU00068 — Produto 68
- **Dados usados:** venda média 5,47/dia (últimos 30 dias); previsão usada 5,47/dia; disponível 30; em trânsito 0; lead time 21 dias; segurança 35 (calculado_estatistico); pedido mínimo 6; caixa com 1.
- **Regra aplicada:** Posição de estoque 30 (disponível 30 + em trânsito 0) no ou abaixo do ponto de pedido 149,8 (= 5,47/dia × 21 dias de lead time + 35 de segurança): comprar. Necessidade = 5,47/dia × 30 dias + 35 de segurança − 30 = 169; pedido mínimo 6 → 169; caixa com 1 → 169 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 32,37/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Beta, leva 21 dias: falta de cerca de 16 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 22 dias, depois da ruptura prevista em 5 dias).

### SKU00126 — Produto 126
- **Dados usados:** venda média 5,60/dia (últimos 30 dias); previsão usada 5,60/dia; disponível 31; em trânsito 0; lead time 23 dias; segurança 34 (calculado_estatistico); pedido mínimo 17; caixa com 1.
- **Regra aplicada:** Posição de estoque 31 (disponível 31 + em trânsito 0) no ou abaixo do ponto de pedido 162,8 (= 5,6/dia × 23 dias de lead time + 34 de segurança): comprar. Necessidade = 5,6/dia × 30 dias + 34 de segurança − 31 = 171; pedido mínimo 17 → 171; caixa com 1 → 171 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 74,78/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 6 dias). O mais rápido, Beta, leva 23 dias: falta de cerca de 17 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 26 dias, depois da ruptura prevista em 6 dias).

### SKU00006 — Produto 6
- **Dados usados:** venda média 5,97/dia (últimos 30 dias); previsão usada 5,99/dia; disponível 34; em trânsito 0; lead time 17 dias; segurança 34 (calculado_estatistico); pedido mínimo 34; caixa com 1.
- **Regra aplicada:** Posição de estoque 34 (disponível 34 + em trânsito 0) no ou abaixo do ponto de pedido 135,8 (= 5,99/dia × 17 dias de lead time + 34 de segurança): comprar. Necessidade = 5,99/dia × 30 dias + 34 de segurança − 34 = 179,7; pedido mínimo 34 → 180; caixa com 1 → 180 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 34,52/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 6 dias). O mais rápido, Alfa, leva 17 dias: falta de cerca de 11 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 25 dias, depois da ruptura prevista em 6 dias).

### SKU00430 — Produto 430
- **Dados usados:** venda média 5,60/dia (últimos 30 dias); previsão usada 5,60/dia; disponível 33; em trânsito 0; lead time 8 dias; segurança 22 (calculado_estatistico); pedido mínimo 36; caixa com 1.
- **Regra aplicada:** Posição de estoque 33 (disponível 33 + em trânsito 0) no ou abaixo do ponto de pedido 66,8 (= 5,6/dia × 8 dias de lead time + 22 de segurança): comprar. Necessidade = 5,6/dia × 30 dias + 22 de segurança − 33 = 157; pedido mínimo 36 → 157; caixa com 1 → 157 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 32,67/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 6 dias). O mais rápido, Beta, leva 8 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 18 dias, depois da ruptura prevista em 6 dias).

### SKU00009 — Produto 9
- **Dados usados:** venda média 6,20/dia (últimos 30 dias); previsão usada 6,20/dia; disponível 37; em trânsito 0; lead time 12 dias; segurança 30 (calculado_estatistico); pedido mínimo 3; caixa com 1.
- **Regra aplicada:** Posição de estoque 37 (disponível 37 + em trânsito 0) no ou abaixo do ponto de pedido 104,4 (= 6,2/dia × 12 dias de lead time + 30 de segurança): comprar. Necessidade = 6,2/dia × 30 dias + 30 de segurança − 37 = 179; pedido mínimo 3 → 179; caixa com 1 → 179 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 33,02/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 6 dias). O mais rápido, Alfa, leva 12 dias: falta de cerca de 6 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 28 dias, depois da ruptura prevista em 6 dias).

### SKU00117 — Produto 117
- **Dados usados:** venda média 7,27/dia (últimos 30 dias); previsão usada 9,08/dia; disponível 55; em trânsito 0; lead time 15 dias; segurança 34 (calculado_estatistico); pedido mínimo 32; caixa com 1.
- **Regra aplicada:** Posição de estoque 55 (disponível 55 + em trânsito 0) no ou abaixo do ponto de pedido 170,2 (= 9,08/dia × 15 dias de lead time + 34 de segurança): comprar. Necessidade = 9,08/dia × 30 dias + 34 de segurança − 55 = 251,5; pedido mínimo 32 → 252; caixa com 1 → 252 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 76,65/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 6 dias). O mais rápido, Alfa, leva 15 dias: falta de cerca de 9 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 24 dias, depois da ruptura prevista em 6 dias).

### SKU00257 — Produto 257
- **Dados usados:** venda média 6,73/dia (últimos 30 dias); previsão usada 6,73/dia; disponível 41; em trânsito 0; lead time 19 dias; segurança 36 (calculado_estatistico); pedido mínimo 18; caixa com 1.
- **Regra aplicada:** Posição de estoque 41 (disponível 41 + em trânsito 0) no ou abaixo do ponto de pedido 163,9 (= 6,73/dia × 19 dias de lead time + 36 de segurança): comprar. Necessidade = 6,73/dia × 30 dias + 36 de segurança − 41 = 197; pedido mínimo 18 → 197; caixa com 1 → 197 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 35,65/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 6 dias). O mais rápido, Beta, leva 19 dias: falta de cerca de 13 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 24 dias, depois da ruptura prevista em 6 dias).

### SKU00358 — Produto 358
- **Dados usados:** venda média 5,53/dia (últimos 30 dias); previsão usada 5,53/dia; disponível 36; em trânsito 0; lead time 9 dias; segurança 23 (calculado_estatistico); pedido mínimo 37; caixa com 1.
- **Regra aplicada:** Posição de estoque 36 (disponível 36 + em trânsito 0) no ou abaixo do ponto de pedido 72,8 (= 5,53/dia × 9 dias de lead time + 23 de segurança): comprar. Necessidade = 5,53/dia × 30 dias + 23 de segurança − 36 = 153; pedido mínimo 37 → 153; caixa com 1 → 153 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 26,59/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Alfa, leva 9 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 15 dias, depois da ruptura prevista em 7 dias).

### SKU00435 — Produto 435
- **Dados usados:** venda média 6,03/dia (últimos 30 dias); previsão usada 7,52/dia; disponível 49; em trânsito 0; lead time 16 dias; segurança 32 (calculado_estatistico); pedido mínimo 5; caixa com 1.
- **Regra aplicada:** Posição de estoque 49 (disponível 49 + em trânsito 0) no ou abaixo do ponto de pedido 152,3 (= 7,52/dia × 16 dias de lead time + 32 de segurança): comprar. Necessidade = 7,52/dia × 30 dias + 32 de segurança − 49 = 208,5; pedido mínimo 5 → 209; caixa com 1 → 209 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 55,56/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Alfa, leva 16 dias: falta de cerca de 9 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 26 dias, depois da ruptura prevista em 7 dias).

### SKU00321 — Produto 321
- **Dados usados:** venda média 5,90/dia (últimos 30 dias); previsão usada 6,46/dia; disponível 43; em trânsito 0; lead time 8 dias; segurança 22 (calculado_estatistico); pedido mínimo 4; caixa com 1.
- **Regra aplicada:** Posição de estoque 43 (disponível 43 + em trânsito 0) no ou abaixo do ponto de pedido 73,6 (= 6,46/dia × 8 dias de lead time + 22 de segurança): comprar. Necessidade = 6,46/dia × 30 dias + 22 de segurança − 43 = 172,7; pedido mínimo 4 → 173; caixa com 1 → 173 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 41,08/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Alfa, leva 8 dias: falta de cerca de 1 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 11 dias, depois da ruptura prevista em 7 dias).

### SKU00086 — Produto 86
- **Dados usados:** venda média 5,27/dia (últimos 30 dias); previsão usada 5,27/dia; disponível 38; em trânsito 0; lead time 9 dias; segurança 26 (calculado_estatistico); pedido mínimo 35; caixa com 1.
- **Regra aplicada:** Posição de estoque 38 (disponível 38 + em trânsito 0) no ou abaixo do ponto de pedido 73,4 (= 5,27/dia × 9 dias de lead time + 26 de segurança): comprar. Necessidade = 5,27/dia × 30 dias + 26 de segurança − 38 = 146; pedido mínimo 35 → 146; caixa com 1 → 146 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 52,53/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Beta, leva 9 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 19 dias, depois da ruptura prevista em 7 dias).

### SKU00479 — Produto 479
- **Dados usados:** venda média 5,90/dia (últimos 30 dias); previsão usada 5,90/dia; disponível 43; em trânsito 0; lead time 23 dias; segurança 36 (calculado_estatistico); pedido mínimo 17; caixa com 1.
- **Regra aplicada:** Posição de estoque 43 (disponível 43 + em trânsito 0) no ou abaixo do ponto de pedido 171,7 (= 5,9/dia × 23 dias de lead time + 36 de segurança): comprar. Necessidade = 5,9/dia × 30 dias + 36 de segurança − 43 = 170; pedido mínimo 17 → 170; caixa com 1 → 170 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 42,69/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Beta, leva 23 dias: falta de cerca de 16 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 26 dias, depois da ruptura prevista em 7 dias).

### SKU00156 — Produto 156
- **Dados usados:** venda média 6,63/dia (últimos 30 dias); previsão usada 6,63/dia; disponível 50; em trânsito 0; lead time 20 dias; segurança 35 (calculado_estatistico); pedido mínimo 20; caixa com 1.
- **Regra aplicada:** Posição de estoque 50 (disponível 50 + em trânsito 0) no ou abaixo do ponto de pedido 167,7 (= 6,63/dia × 20 dias de lead time + 35 de segurança): comprar. Necessidade = 6,63/dia × 30 dias + 35 de segurança − 50 = 184; pedido mínimo 20 → 184; caixa com 1 → 184 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 28,93/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 8 dias). O mais rápido, Beta, leva 20 dias: falta de cerca de 12 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 25 dias, depois da ruptura prevista em 8 dias).

### SKU00407 — Produto 407
- **Dados usados:** venda média 5,97/dia (últimos 30 dias); previsão usada 7,46/dia; disponível 57; em trânsito 0; lead time 9 dias; segurança 24 (calculado_estatistico); pedido mínimo 25; caixa com 1.
- **Regra aplicada:** Posição de estoque 57 (disponível 57 + em trânsito 0) no ou abaixo do ponto de pedido 91,1 (= 7,46/dia × 9 dias de lead time + 24 de segurança): comprar. Necessidade = 7,46/dia × 30 dias + 24 de segurança − 57 = 190,8; pedido mínimo 25 → 191; caixa com 1 → 191 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 52,75/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 8 dias). O mais rápido, Beta, leva 9 dias: falta de cerca de 1 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 20 dias, depois da ruptura prevista em 8 dias).

### SKU00385 — Produto 385
- **Dados usados:** venda média 6,30/dia (últimos 30 dias); previsão usada 6,30/dia; disponível 49; em trânsito 0; lead time 23 dias; segurança 36 (calculado_estatistico); pedido mínimo 11; caixa com 1.
- **Regra aplicada:** Posição de estoque 49 (disponível 49 + em trânsito 0) no ou abaixo do ponto de pedido 180,9 (= 6,3/dia × 23 dias de lead time + 36 de segurança): comprar. Necessidade = 6,3/dia × 30 dias + 36 de segurança − 49 = 176; pedido mínimo 11 → 176; caixa com 1 → 176 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 56,67/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 8 dias). O mais rápido, Beta, leva 23 dias: falta de cerca de 15 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 27 dias, depois da ruptura prevista em 8 dias).

### SKU00466 — Produto 466
- **Dados usados:** venda média 6,70/dia (últimos 30 dias); previsão usada 8,27/dia; disponível 66; em trânsito 0; lead time 13 dias; segurança 30 (calculado_estatistico); pedido mínimo 1; caixa com 1.
- **Regra aplicada:** Posição de estoque 66 (disponível 66 + em trânsito 0) no ou abaixo do ponto de pedido 137,5 (= 8,27/dia × 13 dias de lead time + 30 de segurança): comprar. Necessidade = 8,27/dia × 30 dias + 30 de segurança − 66 = 212; pedido mínimo 1 → 213; caixa com 1 → 213 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 74,58/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 8 dias). O mais rápido, Alfa, leva 13 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 20 dias, depois da ruptura prevista em 8 dias).

### SKU00442 — Produto 442
- **Dados usados:** venda média 6,50/dia (últimos 30 dias); previsão usada 6,50/dia; disponível 52; em trânsito 0; lead time 13 dias; segurança 27 (calculado_estatistico); pedido mínimo 32; caixa com 1.
- **Regra aplicada:** Posição de estoque 52 (disponível 52 + em trânsito 0) no ou abaixo do ponto de pedido 111,5 (= 6,5/dia × 13 dias de lead time + 27 de segurança): comprar. Necessidade = 6,5/dia × 30 dias + 27 de segurança − 52 = 170; pedido mínimo 32 → 170; caixa com 1 → 170 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 13,15/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 8 dias). O mais rápido, Beta, leva 13 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 22 dias, depois da ruptura prevista em 8 dias).

### SKU00312 — Produto 312
- **Dados usados:** venda média 5,50/dia (últimos 30 dias); previsão usada 5,50/dia; disponível 47; em trânsito 0; lead time 12 dias; segurança 27 (calculado_estatistico); pedido mínimo 18; caixa com 1.
- **Regra aplicada:** Posição de estoque 47 (disponível 47 + em trânsito 0) no ou abaixo do ponto de pedido 93 (= 5,5/dia × 12 dias de lead time + 27 de segurança): comprar. Necessidade = 5,5/dia × 30 dias + 27 de segurança − 47 = 145; pedido mínimo 18 → 145; caixa com 1 → 145 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 54,69/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 9 dias). O mais rápido, Alfa, leva 12 dias: falta de cerca de 3 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 24 dias, depois da ruptura prevista em 9 dias).

### SKU00195 — Produto 195
- **Dados usados:** venda média 4,00/dia (últimos 30 dias); previsão usada 4,00/dia; disponível 35; em trânsito 0; lead time 19 dias; segurança 31 (calculado_estatistico); pedido mínimo 25; caixa com 1.
- **Regra aplicada:** Posição de estoque 35 (disponível 35 + em trânsito 0) no ou abaixo do ponto de pedido 107 (= 4/dia × 19 dias de lead time + 31 de segurança): comprar. Necessidade = 4/dia × 30 dias + 31 de segurança − 35 = 116; pedido mínimo 25 → 116; caixa com 1 → 116 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 73,03/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 9 dias). O mais rápido, Beta, leva 19 dias: falta de cerca de 10 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 27 dias, depois da ruptura prevista em 9 dias).

### SKU00240 — Produto 240
- **Dados usados:** venda média 6,13/dia (últimos 30 dias); previsão usada 6,31/dia; disponível 56; em trânsito 0; lead time 11 dias; segurança 24 (calculado_estatistico); pedido mínimo 38; caixa com 1.
- **Regra aplicada:** Posição de estoque 56 (disponível 56 + em trânsito 0) no ou abaixo do ponto de pedido 93,4 (= 6,31/dia × 11 dias de lead time + 24 de segurança): comprar. Necessidade = 6,31/dia × 30 dias + 24 de segurança − 56 = 157,4; pedido mínimo 38 → 158; caixa com 1 → 158 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 67,00/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 9 dias). O mais rápido, Alfa, leva 11 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 13 dias, depois da ruptura prevista em 9 dias).

### SKU00459 — Produto 459
- **Dados usados:** venda média 4,53/dia (últimos 30 dias); previsão usada 4,53/dia; disponível 42; em trânsito 0; lead time 12 dias; segurança 28 (calculado_estatistico); pedido mínimo 36; caixa com 1.
- **Regra aplicada:** Posição de estoque 42 (disponível 42 + em trânsito 0) no ou abaixo do ponto de pedido 82,4 (= 4,53/dia × 12 dias de lead time + 28 de segurança): comprar. Necessidade = 4,53/dia × 30 dias + 28 de segurança − 42 = 122; pedido mínimo 36 → 122; caixa com 1 → 122 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 39,99/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 9 dias). O mais rápido, Beta, leva 12 dias: falta de cerca de 3 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 17 dias, depois da ruptura prevista em 9 dias).

### SKU00411 — Produto 411
- **Dados usados:** venda média 7,60/dia (últimos 30 dias); previsão usada 9,50/dia; disponível 91; em trânsito 0; lead time 11 dias; segurança 26 (calculado_estatistico); pedido mínimo 33; caixa com 1.
- **Regra aplicada:** Posição de estoque 91 (disponível 91 + em trânsito 0) no ou abaixo do ponto de pedido 130,5 (= 9,5/dia × 11 dias de lead time + 26 de segurança): comprar. Necessidade = 9,5/dia × 30 dias + 26 de segurança − 91 = 220; pedido mínimo 33 → 220; caixa com 1 → 220 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 25,63/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 10 dias). O mais rápido, Beta, leva 11 dias: falta de cerca de 1 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 29 dias, depois da ruptura prevista em 10 dias).

### SKU00167 — Produto 167
- **Dados usados:** venda média 6,73/dia (últimos 30 dias); previsão usada 6,83/dia; disponível 66; em trânsito 0; lead time 15 dias; segurança 32 (calculado_estatistico); pedido mínimo 5; caixa com 1.
- **Regra aplicada:** Posição de estoque 66 (disponível 66 + em trânsito 0) no ou abaixo do ponto de pedido 134,5 (= 6,83/dia × 15 dias de lead time + 32 de segurança): comprar. Necessidade = 6,83/dia × 30 dias + 32 de segurança − 66 = 171; pedido mínimo 5 → 172; caixa com 1 → 172 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 68,43/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 10 dias). O mais rápido, Beta, leva 15 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 28 dias, depois da ruptura prevista em 10 dias).

### SKU00456 — Produto 456
- **Dados usados:** venda média 6,00/dia (últimos 30 dias); previsão usada 6,00/dia; disponível 59; em trânsito 0; lead time 26 dias; segurança 45 (calculado_estatistico); pedido mínimo 20; caixa com 1.
- **Regra aplicada:** Posição de estoque 59 (disponível 59 + em trânsito 0) no ou abaixo do ponto de pedido 201 (= 6/dia × 26 dias de lead time + 45 de segurança): comprar. Necessidade = 6/dia × 30 dias + 45 de segurança − 59 = 166; pedido mínimo 20 → 166; caixa com 1 → 166 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 44,80/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 10 dias). O mais rápido, Alfa, leva 26 dias: falta de cerca de 16 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 27 dias, depois da ruptura prevista em 10 dias).

### SKU00177 — Produto 177
- **Dados usados:** venda média 5,90/dia (últimos 30 dias); previsão usada 6,48/dia; disponível 64; em trânsito 0; lead time 12 dias; segurança 23 (calculado_estatistico); pedido mínimo 25; caixa com 1.
- **Regra aplicada:** Posição de estoque 64 (disponível 64 + em trânsito 0) no ou abaixo do ponto de pedido 100,8 (= 6,48/dia × 12 dias de lead time + 23 de segurança): comprar. Necessidade = 6,48/dia × 30 dias + 23 de segurança − 64 = 153,5; pedido mínimo 25 → 154; caixa com 1 → 154 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 44,73/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 10 dias). O mais rápido, Alfa, leva 12 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 14 dias, depois da ruptura prevista em 10 dias).

### SKU00305 — Produto 305
- **Dados usados:** venda média 5,60/dia (últimos 30 dias); previsão usada 5,60/dia; disponível 56; em trânsito 0; lead time 22 dias; segurança 36 (calculado_estatistico); pedido mínimo 46; caixa com 1.
- **Regra aplicada:** Posição de estoque 56 (disponível 56 + em trânsito 0) no ou abaixo do ponto de pedido 159,2 (= 5,6/dia × 22 dias de lead time + 36 de segurança): comprar. Necessidade = 5,6/dia × 30 dias + 36 de segurança − 56 = 148; pedido mínimo 46 → 148; caixa com 1 → 148 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 19,09/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 10 dias). O mais rápido, Alfa, leva 22 dias: falta de cerca de 12 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 25 dias, depois da ruptura prevista em 10 dias).

### SKU00261 — Produto 261
- **Dados usados:** venda média 6,10/dia (últimos 30 dias); previsão usada 6,75/dia; disponível 68; em trânsito 0; lead time 18 dias; segurança 34 (calculado_estatistico); pedido mínimo 5; caixa com 1.
- **Regra aplicada:** Posição de estoque 68 (disponível 68 + em trânsito 0) no ou abaixo do ponto de pedido 155,6 (= 6,75/dia × 18 dias de lead time + 34 de segurança): comprar. Necessidade = 6,75/dia × 30 dias + 34 de segurança − 68 = 168,6; pedido mínimo 5 → 169; caixa com 1 → 169 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 17,45/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 10 dias). O mais rápido, Beta, leva 18 dias: falta de cerca de 8 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 29 dias, depois da ruptura prevista em 10 dias).

### SKU00362 — Produto 362
- **Dados usados:** venda média 7,27/dia (últimos 30 dias); previsão usada 8,25/dia; disponível 89; em trânsito 0; lead time 16 dias; segurança 31 (calculado_estatistico); pedido mínimo 48; caixa com 1.
- **Regra aplicada:** Posição de estoque 89 (disponível 89 + em trânsito 0) no ou abaixo do ponto de pedido 163 (= 8,25/dia × 16 dias de lead time + 31 de segurança): comprar. Necessidade = 8,25/dia × 30 dias + 31 de segurança − 89 = 189,4; pedido mínimo 48 → 190; caixa com 1 → 190 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 59,14/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 11 dias). O mais rápido, Alfa, leva 16 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 25 dias, depois da ruptura prevista em 11 dias).

### SKU00325 — Produto 325
- **Dados usados:** venda média 6,70/dia (últimos 30 dias); previsão usada 8,24/dia; disponível 92; em trânsito 0; lead time 14 dias; segurança 32 (calculado_estatistico); pedido mínimo 7; caixa com 1.
- **Regra aplicada:** Posição de estoque 92 (disponível 92 + em trânsito 0) no ou abaixo do ponto de pedido 147,4 (= 8,24/dia × 14 dias de lead time + 32 de segurança): comprar. Necessidade = 8,24/dia × 30 dias + 32 de segurança − 92 = 187,2; pedido mínimo 7 → 188; caixa com 1 → 188 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 37,91/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 11 dias). O mais rápido, Alfa, leva 14 dias: falta de cerca de 3 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 22 dias, depois da ruptura prevista em 11 dias).

### SKU00252 — Produto 252
- **Dados usados:** venda média 6,53/dia (últimos 30 dias); previsão usada 6,53/dia; disponível 75; em trânsito 0; lead time 16 dias; segurança 29 (calculado_estatistico); pedido mínimo 3; caixa com 1.
- **Regra aplicada:** Posição de estoque 75 (disponível 75 + em trânsito 0) no ou abaixo do ponto de pedido 133,5 (= 6,53/dia × 16 dias de lead time + 29 de segurança): comprar. Necessidade = 6,53/dia × 30 dias + 29 de segurança − 75 = 150; pedido mínimo 3 → 150; caixa com 1 → 150 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 35,09/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 11 dias). O mais rápido, Beta, leva 16 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 22 dias, depois da ruptura prevista em 11 dias).

### SKU00101 — Produto 101
- **Dados usados:** venda média 4,97/dia (últimos 30 dias); previsão usada 6,81/dia; disponível 79; em trânsito 0; lead time 15 dias; segurança 30 (calculado_estatistico); pedido mínimo 42; caixa com 1.
- **Regra aplicada:** Posição de estoque 79 (disponível 79 + em trânsito 0) no ou abaixo do ponto de pedido 132,2 (= 6,81/dia × 15 dias de lead time + 30 de segurança): comprar. Necessidade = 6,81/dia × 30 dias + 30 de segurança − 79 = 155,4; pedido mínimo 42 → 156; caixa com 1 → 156 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 31,10/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 12 dias). O mais rápido, Alfa, leva 15 dias: falta de cerca de 3 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 24 dias, depois da ruptura prevista em 12 dias).

### SKU00258 — Produto 258
- **Dados usados:** venda média 6,03/dia (últimos 30 dias); previsão usada 6,03/dia; disponível 70; em trânsito 0; lead time 14 dias; segurança 29 (calculado_estatistico); pedido mínimo 46; caixa com 1.
- **Regra aplicada:** Posição de estoque 70 (disponível 70 + em trânsito 0) no ou abaixo do ponto de pedido 113,5 (= 6,03/dia × 14 dias de lead time + 29 de segurança): comprar. Necessidade = 6,03/dia × 30 dias + 29 de segurança − 70 = 140; pedido mínimo 46 → 140; caixa com 1 → 140 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 74,96/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 12 dias). O mais rápido, Beta, leva 14 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 15 dias, depois da ruptura prevista em 12 dias).

### SKU00397 — Produto 397
- **Dados usados:** venda média 5,80/dia (últimos 30 dias); previsão usada 6,69/dia; disponível 78; em trânsito 0; lead time 14 dias; segurança 28 (calculado_estatistico); pedido mínimo 38; caixa com 1.
- **Regra aplicada:** Posição de estoque 78 (disponível 78 + em trânsito 0) no ou abaixo do ponto de pedido 121,6 (= 6,69/dia × 14 dias de lead time + 28 de segurança): comprar. Necessidade = 6,69/dia × 30 dias + 28 de segurança − 78 = 150,6; pedido mínimo 38 → 151; caixa com 1 → 151 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 60,01/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 12 dias). O mais rápido, Alfa, leva 14 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 22 dias, depois da ruptura prevista em 12 dias).

### SKU00425 — Produto 425
- **Dados usados:** venda média 6,20/dia (últimos 30 dias); previsão usada 6,20/dia; disponível 79; em trânsito 0; lead time 17 dias; segurança 32 (calculado_estatistico); pedido mínimo 47; caixa com 1.
- **Regra aplicada:** Posição de estoque 79 (disponível 79 + em trânsito 0) no ou abaixo do ponto de pedido 137,4 (= 6,2/dia × 17 dias de lead time + 32 de segurança): comprar. Necessidade = 6,2/dia × 30 dias + 32 de segurança − 79 = 139; pedido mínimo 47 → 139; caixa com 1 → 139 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 5,90/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 13 dias). O mais rápido, Alfa, leva 17 dias: falta de cerca de 4 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 26 dias, depois da ruptura prevista em 13 dias).

### SKU00383 — Produto 383
- **Dados usados:** venda média 7,33/dia (últimos 30 dias); previsão usada 7,33/dia; disponível 96; em trânsito 0; lead time 23 dias; segurança 39 (calculado_estatistico); pedido mínimo 13; caixa com 1.
- **Regra aplicada:** Posição de estoque 96 (disponível 96 + em trânsito 0) no ou abaixo do ponto de pedido 207,7 (= 7,33/dia × 23 dias de lead time + 39 de segurança): comprar. Necessidade = 7,33/dia × 30 dias + 39 de segurança − 96 = 163; pedido mínimo 13 → 163; caixa com 1 → 163 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 68,16/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 13 dias). O mais rápido, Beta, leva 23 dias: falta de cerca de 10 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 24 dias, depois da ruptura prevista em 13 dias).

### SKU00205 — Produto 205
- **Dados usados:** venda média 6,87/dia (últimos 30 dias); previsão usada 7,92/dia; disponível 106; em trânsito 0; lead time 14 dias; segurança 30 (calculado_estatistico); pedido mínimo 22; caixa com 1.
- **Regra aplicada:** Posição de estoque 106 (disponível 106 + em trânsito 0) no ou abaixo do ponto de pedido 140,9 (= 7,92/dia × 14 dias de lead time + 30 de segurança): comprar. Necessidade = 7,92/dia × 30 dias + 30 de segurança − 106 = 161,6; pedido mínimo 22 → 162; caixa com 1 → 162 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 75,20/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 13 dias). O mais rápido, Beta, leva 14 dias: falta de cerca de 1 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 22 dias, depois da ruptura prevista em 13 dias).

### SKU00313 — Produto 313
- **Dados usados:** venda média 6,63/dia (últimos 30 dias); previsão usada 8,29/dia; disponível 112; em trânsito 0; lead time 20 dias; segurança 37 (calculado_estatistico); pedido mínimo 40; caixa com 1.
- **Regra aplicada:** Posição de estoque 112 (disponível 112 + em trânsito 0) no ou abaixo do ponto de pedido 202,8 (= 8,29/dia × 20 dias de lead time + 37 de segurança): comprar. Necessidade = 8,29/dia × 30 dias + 37 de segurança − 112 = 173,8; pedido mínimo 40 → 174; caixa com 1 → 174 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 42,93/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 14 dias). O mais rápido, Beta, leva 20 dias: falta de cerca de 6 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 22 dias, depois da ruptura prevista em 14 dias).

### SKU00485 — Produto 485
- **Dados usados:** venda média 6,37/dia (últimos 30 dias); previsão usada 6,66/dia; disponível 93; em trânsito 0; lead time 14 dias; segurança 29 (calculado_estatistico); pedido mínimo 36; caixa com 1.
- **Regra aplicada:** Posição de estoque 93 (disponível 93 + em trânsito 0) no ou abaixo do ponto de pedido 122,2 (= 6,66/dia × 14 dias de lead time + 29 de segurança): comprar. Necessidade = 6,66/dia × 30 dias + 29 de segurança − 93 = 135,7; pedido mínimo 36 → 136; caixa com 1 → 136 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 9,41/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 14 dias). O mais rápido, Beta, leva 14 dias: falta de cerca de 0 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 28 dias, depois da ruptura prevista em 14 dias).

### SKU00096 — Produto 96
- **Dados usados:** venda média 6,27/dia (últimos 30 dias); previsão usada 6,27/dia; disponível 95; em trânsito 0; lead time 28 dias; segurança 41 (calculado_estatistico); pedido mínimo 3; caixa com 1.
- **Regra aplicada:** Posição de estoque 95 (disponível 95 + em trânsito 0) no ou abaixo do ponto de pedido 216,5 (= 6,27/dia × 28 dias de lead time + 41 de segurança): comprar. Necessidade = 6,27/dia × 30 dias + 41 de segurança − 95 = 134; pedido mínimo 3 → 134; caixa com 1 → 134 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 13,20/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 15 dias). O mais rápido, Alfa, leva 28 dias: falta de cerca de 13 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 28 dias, depois da ruptura prevista em 15 dias).

### SKU00210 — Produto 210
- **Dados usados:** venda média 6,00/dia (últimos 30 dias); previsão usada 6,70/dia; disponível 104; em trânsito 0; lead time 20 dias; segurança 36 (calculado_estatistico); pedido mínimo 15; caixa com 1.
- **Regra aplicada:** Posição de estoque 104 (disponível 104 + em trânsito 0) no ou abaixo do ponto de pedido 169,9 (= 6,7/dia × 20 dias de lead time + 36 de segurança): comprar. Necessidade = 6,7/dia × 30 dias + 36 de segurança − 104 = 132,9; pedido mínimo 15 → 133; caixa com 1 → 133 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 24,34/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 16 dias). O mais rápido, Beta, leva 20 dias: falta de cerca de 4 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 22 dias, depois da ruptura prevista em 16 dias).

### SKU00087 — Produto 87
- **Dados usados:** venda média 6,90/dia (últimos 30 dias); previsão usada 7,98/dia; disponível 124; em trânsito 0; lead time 22 dias; segurança 40 (calculado_estatistico); pedido mínimo 49; caixa com 1.
- **Regra aplicada:** Posição de estoque 124 (disponível 124 + em trânsito 0) no ou abaixo do ponto de pedido 215,6 (= 7,98/dia × 22 dias de lead time + 40 de segurança): comprar. Necessidade = 7,98/dia × 30 dias + 40 de segurança − 124 = 155,4; pedido mínimo 49 → 156; caixa com 1 → 156 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 51,53/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 16 dias). O mais rápido, Alfa, leva 22 dias: falta de cerca de 6 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 26 dias, depois da ruptura prevista em 16 dias).

### SKU00418 — Produto 418
- **Dados usados:** venda média 6,40/dia (últimos 30 dias); previsão usada 7,46/dia; disponível 118; em trânsito 0; lead time 23 dias; segurança 41 (calculado_estatistico); pedido mínimo 11; caixa com 1.
- **Regra aplicada:** Posição de estoque 118 (disponível 118 + em trânsito 0) no ou abaixo do ponto de pedido 212,5 (= 7,46/dia × 23 dias de lead time + 41 de segurança): comprar. Necessidade = 7,46/dia × 30 dias + 41 de segurança − 118 = 146,8; pedido mínimo 11 → 147; caixa com 1 → 147 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 8,45/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 16 dias). O mais rápido, Beta, leva 23 dias: falta de cerca de 7 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 28 dias, depois da ruptura prevista em 16 dias).

### SKU00022 — Produto 22
- **Dados usados:** venda média 4,57/dia (últimos 30 dias); previsão usada 4,57/dia; disponível 73; em trânsito 0; lead time 19 dias; segurança 35 (calculado_estatistico); pedido mínimo 5; caixa com 1.
- **Regra aplicada:** Posição de estoque 73 (disponível 73 + em trânsito 0) no ou abaixo do ponto de pedido 121,8 (= 4,57/dia × 19 dias de lead time + 35 de segurança): comprar. Necessidade = 4,57/dia × 30 dias + 35 de segurança − 73 = 99; pedido mínimo 5 → 99; caixa com 1 → 99 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 75,20/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 16 dias). O mais rápido, Alfa, leva 19 dias: falta de cerca de 3 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 23 dias, depois da ruptura prevista em 16 dias).

### SKU00398 — Produto 398
- **Dados usados:** venda média 6,17/dia (últimos 30 dias); previsão usada 6,80/dia; disponível 112; em trânsito 0; lead time 29 dias; segurança 41 (calculado_estatistico); pedido mínimo 9; caixa com 1.
- **Regra aplicada:** Posição de estoque 112 (disponível 112 + em trânsito 0) no ou abaixo do ponto de pedido 238,2 (= 6,8/dia × 29 dias de lead time + 41 de segurança): comprar. Necessidade = 6,8/dia × 30 dias + 41 de segurança − 112 = 133; pedido mínimo 9 → 134; caixa com 1 → 134 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 52,00/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 16 dias). O mais rápido, Beta, leva 29 dias: falta de cerca de 13 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 29 dias, depois da ruptura prevista em 16 dias).

### SKU00341 — Produto 341
- **Dados usados:** venda média 6,43/dia (últimos 30 dias); previsão usada 6,43/dia; disponível 116; em trânsito 0; lead time 21 dias; segurança 37 (calculado_estatistico); pedido mínimo 1; caixa com 1.
- **Regra aplicada:** Posição de estoque 116 (disponível 116 + em trânsito 0) no ou abaixo do ponto de pedido 172,1 (= 6,43/dia × 21 dias de lead time + 37 de segurança): comprar. Necessidade = 6,43/dia × 30 dias + 37 de segurança − 116 = 114; pedido mínimo 1 → 114; caixa com 1 → 114 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 47,84/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 18 dias). O mais rápido, Beta, leva 21 dias: falta de cerca de 3 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 23 dias, depois da ruptura prevista em 18 dias).

### SKU00446 — Produto 446
- **Dados usados:** venda média 5,50/dia (últimos 30 dias); previsão usada 6,88/dia; disponível 125; em trânsito 0; lead time 23 dias; segurança 33 (calculado_estatistico); pedido mínimo 5; caixa com 1.
- **Regra aplicada:** Posição de estoque 125 (disponível 125 + em trânsito 0) no ou abaixo do ponto de pedido 191,1 (= 6,88/dia × 23 dias de lead time + 33 de segurança): comprar. Necessidade = 6,88/dia × 30 dias + 33 de segurança − 125 = 114,2; pedido mínimo 5 → 115; caixa com 1 → 115 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 63,71/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 18 dias). O mais rápido, Alfa, leva 23 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 25 dias, depois da ruptura prevista em 18 dias).

### SKU00308 — Produto 308
- **Dados usados:** venda média 6,30/dia (últimos 30 dias); previsão usada 6,30/dia; disponível 126; em trânsito 0; lead time 22 dias; segurança 37 (calculado_estatistico); pedido mínimo 32; caixa com 1.
- **Regra aplicada:** Posição de estoque 126 (disponível 126 + em trânsito 0) no ou abaixo do ponto de pedido 175,6 (= 6,3/dia × 22 dias de lead time + 37 de segurança): comprar. Necessidade = 6,3/dia × 30 dias + 37 de segurança − 126 = 100; pedido mínimo 32 → 100; caixa com 1 → 100 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 8,81/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 20 dias). O mais rápido, Beta, leva 22 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 23 dias, depois da ruptura prevista em 20 dias).

### SKU00029 — Produto 29
- **Dados usados:** venda média 6,37/dia (últimos 30 dias); previsão usada 7,90/dia; disponível 177; em trânsito 0; lead time 23 dias; segurança 39 (calculado_estatistico); pedido mínimo 17; caixa com 1.
- **Regra aplicada:** Posição de estoque 177 (disponível 177 + em trânsito 0) no ou abaixo do ponto de pedido 220,7 (= 7,9/dia × 23 dias de lead time + 39 de segurança): comprar. Necessidade = 7,9/dia × 30 dias + 39 de segurança − 177 = 99; pedido mínimo 17 → 100; caixa com 1 → 100 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 72,38/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 22 dias). O mais rápido, Beta, leva 23 dias: falta de cerca de 1 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 28 dias, depois da ruptura prevista em 22 dias).

### SKU00409 — Produto 409
- **Dados usados:** venda média 7,27/dia (últimos 30 dias); previsão usada 7,27/dia; disponível 5; em trânsito 0; lead time 18 dias; segurança 26 (calculado_estatistico); pedido mínimo 7; caixa com 1.
- **Regra aplicada:** Posição de estoque 5 (disponível 5 + em trânsito 0) no ou abaixo do ponto de pedido 156,8 (= 7,27/dia × 18 dias de lead time + 26 de segurança): comprar. Necessidade = 7,27/dia × 30 dias + 26 de segurança − 5 = 239; pedido mínimo 7 → 239; caixa com 1 → 239 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 19,15/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 1 dias). O mais rápido, Alfa, leva 18 dias: falta de cerca de 17 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 18 dias, depois da ruptura prevista em 1 dias).

### SKU00299 — Produto 299
- **Dados usados:** venda média 6,37/dia (últimos 30 dias); previsão usada 7,33/dia; disponível 8; em trânsito 0; lead time 14 dias; segurança 20 (calculado_estatistico); pedido mínimo 45; caixa com 1.
- **Regra aplicada:** Posição de estoque 8 (disponível 8 + em trânsito 0) no ou abaixo do ponto de pedido 122,7 (= 7,33/dia × 14 dias de lead time + 20 de segurança): comprar. Necessidade = 7,33/dia × 30 dias + 20 de segurança − 8 = 232; pedido mínimo 45 → 233; caixa com 1 → 233 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 45,29/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 1 dias). O mais rápido, Alfa, leva 14 dias: falta de cerca de 13 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 21 dias, depois da ruptura prevista em 1 dias).

### SKU00116 — Produto 116
- **Dados usados:** venda média 7,17/dia (últimos 30 dias); previsão usada 7,17/dia; disponível 14; em trânsito 0; lead time 9 dias; segurança 18 (calculado_estatistico); pedido mínimo 28; caixa com 1.
- **Regra aplicada:** Posição de estoque 14 (disponível 14 + em trânsito 0) no ou abaixo do ponto de pedido 82,5 (= 7,17/dia × 9 dias de lead time + 18 de segurança): comprar. Necessidade = 7,17/dia × 30 dias + 18 de segurança − 14 = 219; pedido mínimo 28 → 219; caixa com 1 → 219 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 12,64/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 2 dias). O mais rápido, Beta, leva 9 dias: falta de cerca de 7 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 11 dias, depois da ruptura prevista em 2 dias).

### SKU00146 — Produto 146
- **Dados usados:** venda média 4,87/dia (últimos 30 dias); previsão usada 4,87/dia; disponível 13; em trânsito 0; lead time 11 dias; segurança 20 (calculado_estatistico); pedido mínimo 38; caixa com 1.
- **Regra aplicada:** Posição de estoque 13 (disponível 13 + em trânsito 0) no ou abaixo do ponto de pedido 73,5 (= 4,87/dia × 11 dias de lead time + 20 de segurança): comprar. Necessidade = 4,87/dia × 30 dias + 20 de segurança − 13 = 153; pedido mínimo 38 → 153; caixa com 1 → 153 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 78,76/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 3 dias). O mais rápido, Beta, leva 11 dias: falta de cerca de 8 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 18 dias, depois da ruptura prevista em 3 dias).

### SKU00055 — Produto 55
- **Dados usados:** venda média 5,80/dia (últimos 30 dias); previsão usada 5,80/dia; disponível 17; em trânsito 0; lead time 8 dias; segurança 17 (calculado_estatistico); pedido mínimo 6; caixa com 1.
- **Regra aplicada:** Posição de estoque 17 (disponível 17 + em trânsito 0) no ou abaixo do ponto de pedido 63,4 (= 5,8/dia × 8 dias de lead time + 17 de segurança): comprar. Necessidade = 5,8/dia × 30 dias + 17 de segurança − 17 = 174; pedido mínimo 6 → 174; caixa com 1 → 174 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 15,06/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 3 dias). O mais rápido, Beta, leva 8 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 22 dias, depois da ruptura prevista em 3 dias).

### SKU00044 — Produto 44
- **Dados usados:** venda média 7,33/dia (últimos 30 dias); previsão usada 7,33/dia; disponível 27; em trânsito 0; lead time 11 dias; segurança 22 (calculado_estatistico); pedido mínimo 3; caixa com 1.
- **Regra aplicada:** Posição de estoque 27 (disponível 27 + em trânsito 0) no ou abaixo do ponto de pedido 102,7 (= 7,33/dia × 11 dias de lead time + 22 de segurança): comprar. Necessidade = 7,33/dia × 30 dias + 22 de segurança − 27 = 215; pedido mínimo 3 → 215; caixa com 1 → 215 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 65,07/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 4 dias). O mais rápido, Beta, leva 11 dias: falta de cerca de 7 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 29 dias, depois da ruptura prevista em 4 dias).

### SKU00438 — Produto 438
- **Dados usados:** venda média 6,07/dia (últimos 30 dias); previsão usada 6,07/dia; disponível 32; em trânsito 0; lead time 9 dias; segurança 21 (calculado_estatistico); pedido mínimo 6; caixa com 1.
- **Regra aplicada:** Posição de estoque 32 (disponível 32 + em trânsito 0) no ou abaixo do ponto de pedido 75,6 (= 6,07/dia × 9 dias de lead time + 21 de segurança): comprar. Necessidade = 6,07/dia × 30 dias + 21 de segurança − 32 = 171; pedido mínimo 6 → 171; caixa com 1 → 171 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 71,38/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Beta, leva 9 dias: falta de cerca de 4 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 25 dias, depois da ruptura prevista em 5 dias).

### SKU00364 — Produto 364
- **Dados usados:** venda média 7,40/dia (últimos 30 dias); previsão usada 8,56/dia; disponível 46; em trânsito 0; lead time 10 dias; segurança 19 (calculado_estatistico); pedido mínimo 5; caixa com 1.
- **Regra aplicada:** Posição de estoque 46 (disponível 46 + em trânsito 0) no ou abaixo do ponto de pedido 104,6 (= 8,56/dia × 10 dias de lead time + 19 de segurança): comprar. Necessidade = 8,56/dia × 30 dias + 19 de segurança − 46 = 229,8; pedido mínimo 5 → 230; caixa com 1 → 230 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 35,93/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Alfa, leva 10 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 20 dias, depois da ruptura prevista em 5 dias).

### SKU00197 — Produto 197
- **Dados usados:** venda média 6,93/dia (últimos 30 dias); previsão usada 8,67/dia; disponível 47; em trânsito 0; lead time 16 dias; segurança 26 (calculado_estatistico); pedido mínimo 22; caixa com 1.
- **Regra aplicada:** Posição de estoque 47 (disponível 47 + em trânsito 0) no ou abaixo do ponto de pedido 164,7 (= 8,67/dia × 16 dias de lead time + 26 de segurança): comprar. Necessidade = 8,67/dia × 30 dias + 26 de segurança − 47 = 239; pedido mínimo 22 → 239; caixa com 1 → 239 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 14,44/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Alfa, leva 16 dias: falta de cerca de 11 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 25 dias, depois da ruptura prevista em 5 dias).

### SKU00496 — Produto 496
- **Dados usados:** venda média 6,60/dia (últimos 30 dias); previsão usada 8,25/dia; disponível 47; em trânsito 0; lead time 17 dias; segurança 24 (calculado_estatistico); pedido mínimo 7; caixa com 1.
- **Regra aplicada:** Posição de estoque 47 (disponível 47 + em trânsito 0) no ou abaixo do ponto de pedido 164,2 (= 8,25/dia × 17 dias de lead time + 24 de segurança): comprar. Necessidade = 8,25/dia × 30 dias + 24 de segurança − 47 = 224,5; pedido mínimo 7 → 225; caixa com 1 → 225 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 29,01/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 6 dias). O mais rápido, Beta, leva 17 dias: falta de cerca de 11 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 27 dias, depois da ruptura prevista em 6 dias).

### SKU00032 — Produto 32
- **Dados usados:** venda média 5,37/dia (últimos 30 dias); previsão usada 5,37/dia; disponível 36; em trânsito 0; lead time 9 dias; segurança 18 (calculado_estatistico); pedido mínimo 28; caixa com 1.
- **Regra aplicada:** Posição de estoque 36 (disponível 36 + em trânsito 0) no ou abaixo do ponto de pedido 66,3 (= 5,37/dia × 9 dias de lead time + 18 de segurança): comprar. Necessidade = 5,37/dia × 30 dias + 18 de segurança − 36 = 143; pedido mínimo 28 → 143; caixa com 1 → 143 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 75,21/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Beta, leva 9 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 23 dias, depois da ruptura prevista em 7 dias).

### SKU00272 — Produto 272
- **Dados usados:** venda média 7,00/dia (últimos 30 dias); previsão usada 8,75/dia; disponível 60; em trânsito 0; lead time 7 dias; segurança 18 (calculado_estatistico); pedido mínimo 5; caixa com 1.
- **Regra aplicada:** Posição de estoque 60 (disponível 60 + em trânsito 0) no ou abaixo do ponto de pedido 79,2 (= 8,75/dia × 7 dias de lead time + 18 de segurança): comprar. Necessidade = 8,75/dia × 30 dias + 18 de segurança − 60 = 220,5; pedido mínimo 5 → 221; caixa com 1 → 221 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 65,82/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Beta, leva 7 dias: falta de cerca de 0 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 29 dias, depois da ruptura prevista em 7 dias).

### SKU00208 — Produto 208
- **Dados usados:** venda média 6,30/dia (últimos 30 dias); previsão usada 7,55/dia; disponível 105; em trânsito 0; lead time 28 dias; segurança 31 (calculado_estatistico); pedido mínimo 48; caixa com 1.
- **Regra aplicada:** Posição de estoque 105 (disponível 105 + em trânsito 0) no ou abaixo do ponto de pedido 242,5 (= 7,55/dia × 28 dias de lead time + 31 de segurança): comprar. Necessidade = 7,55/dia × 30 dias + 31 de segurança − 105 = 152,6; pedido mínimo 48 → 153; caixa com 1 → 153 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 60,87/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 14 dias). O mais rápido, Beta, leva 28 dias: falta de cerca de 14 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 28 dias, depois da ruptura prevista em 14 dias).

### SKU00412 — Produto 412
- **Dados usados:** venda média 6,93/dia (últimos 30 dias); previsão usada 7,54/dia; disponível 111; em trânsito 0; lead time 22 dias; segurança 27 (calculado_estatistico); pedido mínimo 4; caixa com 1.
- **Regra aplicada:** Posição de estoque 111 (disponível 111 + em trânsito 0) no ou abaixo do ponto de pedido 192,9 (= 7,54/dia × 22 dias de lead time + 27 de segurança): comprar. Necessidade = 7,54/dia × 30 dias + 27 de segurança − 111 = 142,2; pedido mínimo 4 → 143; caixa com 1 → 143 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 9,12/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 15 dias). O mais rápido, Alfa, leva 22 dias: falta de cerca de 7 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 28 dias, depois da ruptura prevista em 15 dias).

### SKU00494 — Produto 494
- **Dados usados:** venda média 5,97/dia (últimos 30 dias); previsão usada 7,46/dia; disponível 115; em trânsito 0; lead time 16 dias; segurança 22 (calculado_estatistico); pedido mínimo 35; caixa com 1.
- **Regra aplicada:** Posição de estoque 115 (disponível 115 + em trânsito 0) no ou abaixo do ponto de pedido 141,3 (= 7,46/dia × 16 dias de lead time + 22 de segurança): comprar. Necessidade = 7,46/dia × 30 dias + 22 de segurança − 115 = 130,8; pedido mínimo 35 → 131; caixa com 1 → 131 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 10,04/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 15 dias). O mais rápido, Alfa, leva 16 dias: falta de cerca de 1 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 19 dias, depois da ruptura prevista em 15 dias).

### SKU00188 — Produto 188
- **Dados usados:** venda média 5,40/dia (últimos 30 dias); previsão usada 5,40/dia; disponível 95; em trânsito 0; lead time 24 dias; segurança 29 (calculado_estatistico); pedido mínimo 7; caixa com 1.
- **Regra aplicada:** Posição de estoque 95 (disponível 95 + em trânsito 0) no ou abaixo do ponto de pedido 158,6 (= 5,4/dia × 24 dias de lead time + 29 de segurança): comprar. Necessidade = 5,4/dia × 30 dias + 29 de segurança − 95 = 96; pedido mínimo 7 → 96; caixa com 1 → 96 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 16,42/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 18 dias). O mais rápido, Alfa, leva 24 dias: falta de cerca de 6 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 24 dias, depois da ruptura prevista em 18 dias).

### SKU00223 — Produto 223
- **Dados usados:** venda média 4,53/dia (últimos 30 dias); previsão usada 4,53/dia; disponível 80; em trânsito 0; lead time 22 dias; segurança 25 (calculado_estatistico); pedido mínimo 41; caixa com 1.
- **Regra aplicada:** Posição de estoque 80 (disponível 80 + em trânsito 0) no ou abaixo do ponto de pedido 124,7 (= 4,53/dia × 22 dias de lead time + 25 de segurança): comprar. Necessidade = 4,53/dia × 30 dias + 25 de segurança − 80 = 81; pedido mínimo 41 → 81; caixa com 1 → 81 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 66,59/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 18 dias). O mais rápido, Alfa, leva 22 dias: falta de cerca de 4 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 28 dias, depois da ruptura prevista em 18 dias).

### SKU00380 — Produto 380
- **Dados usados:** venda média 5,63/dia (últimos 30 dias); previsão usada 5,63/dia; disponível 2; em trânsito 0; lead time 5 dias; segurança 10 (calculado_estatistico); pedido mínimo 31; caixa com 1.
- **Regra aplicada:** Posição de estoque 2 (disponível 2 + em trânsito 0) no ou abaixo do ponto de pedido 38,2 (= 5,63/dia × 5 dias de lead time + 10 de segurança): comprar. Necessidade = 5,63/dia × 30 dias + 10 de segurança − 2 = 177; pedido mínimo 31 → 177; caixa com 1 → 177 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 71,16/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 0 dias). O mais rápido, Beta, leva 5 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 23 dias, depois da ruptura prevista em 0 dias).

### SKU00477 — Produto 477
- **Dados usados:** venda média 6,10/dia (últimos 30 dias); previsão usada 6,10/dia; disponível 7; em trânsito 0; lead time 21 dias; segurança 22 (calculado_estatistico); pedido mínimo 22; caixa com 1.
- **Regra aplicada:** Posição de estoque 7 (disponível 7 + em trânsito 0) no ou abaixo do ponto de pedido 150,1 (= 6,1/dia × 21 dias de lead time + 22 de segurança): comprar. Necessidade = 6,1/dia × 30 dias + 22 de segurança − 7 = 198; pedido mínimo 22 → 198; caixa com 1 → 198 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 24,89/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 1 dias). O mais rápido, Beta, leva 21 dias: falta de cerca de 20 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 29 dias, depois da ruptura prevista em 1 dias).

### SKU00232 — Produto 232
- **Dados usados:** venda média 4,53/dia (últimos 30 dias); previsão usada 4,53/dia; disponível 7; em trânsito 0; lead time 15 dias; segurança 21 (calculado_estatistico); pedido mínimo 11; caixa com 1.
- **Regra aplicada:** Posição de estoque 7 (disponível 7 + em trânsito 0) no ou abaixo do ponto de pedido 89 (= 4,53/dia × 15 dias de lead time + 21 de segurança): comprar. Necessidade = 4,53/dia × 30 dias + 21 de segurança − 7 = 150; pedido mínimo 11 → 150; caixa com 1 → 150 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 20,63/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 2 dias). O mais rápido, Alfa, leva 15 dias: falta de cerca de 13 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 21 dias, depois da ruptura prevista em 2 dias).

### SKU00137 — Produto 137
- **Dados usados:** venda média 6,20/dia (últimos 30 dias); previsão usada 7,37/dia; disponível 12; em trânsito 0; lead time 12 dias; segurança 19 (calculado_estatistico); pedido mínimo 37; caixa com 1.
- **Regra aplicada:** Posição de estoque 12 (disponível 12 + em trânsito 0) no ou abaixo do ponto de pedido 107,4 (= 7,37/dia × 12 dias de lead time + 19 de segurança): comprar. Necessidade = 7,37/dia × 30 dias + 19 de segurança − 12 = 228; pedido mínimo 37 → 229; caixa com 1 → 229 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 28,79/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 2 dias). O mais rápido, Beta, leva 12 dias: falta de cerca de 10 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 21 dias, depois da ruptura prevista em 2 dias).

### SKU00035 — Produto 35
- **Dados usados:** venda média 4,73/dia (últimos 30 dias); previsão usada 4,73/dia; disponível 25; em trânsito 0; lead time 16 dias; segurança 20 (calculado_estatistico); pedido mínimo 29; caixa com 1.
- **Regra aplicada:** Posição de estoque 25 (disponível 25 + em trânsito 0) no ou abaixo do ponto de pedido 95,7 (= 4,73/dia × 16 dias de lead time + 20 de segurança): comprar. Necessidade = 4,73/dia × 30 dias + 20 de segurança − 25 = 137; pedido mínimo 29 → 137; caixa com 1 → 137 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 56,46/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Beta, leva 16 dias: falta de cerca de 11 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 26 dias, depois da ruptura prevista em 5 dias).

### SKU00132 — Produto 132
- **Dados usados:** venda média 6,63/dia (últimos 30 dias); previsão usada 6,63/dia; disponível 36; em trânsito 0; lead time 12 dias; segurança 18 (calculado_estatistico); pedido mínimo 13; caixa com 1.
- **Regra aplicada:** Posição de estoque 36 (disponível 36 + em trânsito 0) no ou abaixo do ponto de pedido 97,6 (= 6,63/dia × 12 dias de lead time + 18 de segurança): comprar. Necessidade = 6,63/dia × 30 dias + 18 de segurança − 36 = 181; pedido mínimo 13 → 181; caixa com 1 → 181 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 73,91/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 5 dias). O mais rápido, Beta, leva 12 dias: falta de cerca de 7 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 27 dias, depois da ruptura prevista em 5 dias).

### SKU00242 — Produto 242
- **Dados usados:** venda média 5,70/dia (últimos 30 dias); previsão usada 5,90/dia; disponível 37; em trânsito 0; lead time 14 dias; segurança 21 (calculado_estatistico); pedido mínimo 1; caixa com 1.
- **Regra aplicada:** Posição de estoque 37 (disponível 37 + em trânsito 0) no ou abaixo do ponto de pedido 103,6 (= 5,9/dia × 14 dias de lead time + 21 de segurança): comprar. Necessidade = 5,9/dia × 30 dias + 21 de segurança − 37 = 161; pedido mínimo 1 → 161; caixa com 1 → 161 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 20,92/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 6 dias). O mais rápido, Beta, leva 14 dias: falta de cerca de 8 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 20 dias, depois da ruptura prevista em 6 dias).

### SKU00170 — Produto 170
- **Dados usados:** venda média 5,90/dia (últimos 30 dias); previsão usada 6,65/dia; disponível 42; em trânsito 0; lead time 23 dias; segurança 24 (calculado_estatistico); pedido mínimo 15; caixa com 1.
- **Regra aplicada:** Posição de estoque 42 (disponível 42 + em trânsito 0) no ou abaixo do ponto de pedido 176,9 (= 6,65/dia × 23 dias de lead time + 24 de segurança): comprar. Necessidade = 6,65/dia × 30 dias + 24 de segurança − 42 = 181,4; pedido mínimo 15 → 182; caixa com 1 → 182 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 32,84/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 6 dias). O mais rápido, Alfa, leva 23 dias: falta de cerca de 17 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 25 dias, depois da ruptura prevista em 6 dias).

### SKU00417 — Produto 417
- **Dados usados:** venda média 7,23/dia (últimos 30 dias); previsão usada 7,23/dia; disponível 48; em trânsito 0; lead time 9 dias; segurança 17 (calculado_estatistico); pedido mínimo 30; caixa com 1.
- **Regra aplicada:** Posição de estoque 48 (disponível 48 + em trânsito 0) no ou abaixo do ponto de pedido 82,1 (= 7,23/dia × 9 dias de lead time + 17 de segurança): comprar. Necessidade = 7,23/dia × 30 dias + 17 de segurança − 48 = 186; pedido mínimo 30 → 186; caixa com 1 → 186 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 76,49/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Alfa, leva 9 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 26 dias, depois da ruptura prevista em 7 dias).

### SKU00309 — Produto 309
- **Dados usados:** venda média 6,43/dia (últimos 30 dias); previsão usada 6,43/dia; disponível 43; em trânsito 0; lead time 17 dias; segurança 21 (calculado_estatistico); pedido mínimo 44; caixa com 1.
- **Regra aplicada:** Posição de estoque 43 (disponível 43 + em trânsito 0) no ou abaixo do ponto de pedido 130,4 (= 6,43/dia × 17 dias de lead time + 21 de segurança): comprar. Necessidade = 6,43/dia × 30 dias + 21 de segurança − 43 = 171; pedido mínimo 44 → 171; caixa com 1 → 171 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 40,67/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 7 dias). O mais rápido, Beta, leva 17 dias: falta de cerca de 10 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 19 dias, depois da ruptura prevista em 7 dias).

### SKU00071 — Produto 71
- **Dados usados:** venda média 7,93/dia (últimos 30 dias); previsão usada 9,15/dia; disponível 75; em trânsito 0; lead time 13 dias; segurança 18 (calculado_estatistico); pedido mínimo 1; caixa com 1.
- **Regra aplicada:** Posição de estoque 75 (disponível 75 + em trânsito 0) no ou abaixo do ponto de pedido 137 (= 9,15/dia × 13 dias de lead time + 18 de segurança): comprar. Necessidade = 9,15/dia × 30 dias + 18 de segurança − 75 = 217,6; pedido mínimo 1 → 218; caixa com 1 → 218 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 20,68/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 8 dias). O mais rápido, Alfa, leva 13 dias: falta de cerca de 5 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 23 dias, depois da ruptura prevista em 8 dias).

### SKU00073 — Produto 73
- **Dados usados:** venda média 6,20/dia (últimos 30 dias); previsão usada 6,20/dia; disponível 51; em trânsito 0; lead time 10 dias; segurança 17 (calculado_estatistico); pedido mínimo 42; caixa com 1.
- **Regra aplicada:** Posição de estoque 51 (disponível 51 + em trânsito 0) no ou abaixo do ponto de pedido 79 (= 6,2/dia × 10 dias de lead time + 17 de segurança): comprar. Necessidade = 6,2/dia × 30 dias + 17 de segurança − 51 = 152; pedido mínimo 42 → 152; caixa com 1 → 152 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 79,27/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 8 dias). O mais rápido, Alfa, leva 10 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 21 dias, depois da ruptura prevista em 8 dias).

### SKU00099 — Produto 99
- **Dados usados:** venda média 6,03/dia (últimos 30 dias); previsão usada 6,03/dia; disponível 55; em trânsito 0; lead time 11 dias; segurança 16 (calculado_estatistico); pedido mínimo 34; caixa com 1.
- **Regra aplicada:** Posição de estoque 55 (disponível 55 + em trânsito 0) no ou abaixo do ponto de pedido 82,4 (= 6,03/dia × 11 dias de lead time + 16 de segurança): comprar. Necessidade = 6,03/dia × 30 dias + 16 de segurança − 55 = 142; pedido mínimo 34 → 142; caixa com 1 → 142 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 7,22/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 9 dias). O mais rápido, Beta, leva 11 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 16 dias, depois da ruptura prevista em 9 dias).

### SKU00328 — Produto 328
- **Dados usados:** venda média 5,63/dia (últimos 30 dias); previsão usada 5,63/dia; disponível 56; em trânsito 0; lead time 16 dias; segurança 21 (calculado_estatistico); pedido mínimo 44; caixa com 1.
- **Regra aplicada:** Posição de estoque 56 (disponível 56 + em trânsito 0) no ou abaixo do ponto de pedido 111,1 (= 5,63/dia × 16 dias de lead time + 21 de segurança): comprar. Necessidade = 5,63/dia × 30 dias + 21 de segurança − 56 = 134; pedido mínimo 44 → 134; caixa com 1 → 134 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 73,15/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 10 dias). O mais rápido, Alfa, leva 16 dias: falta de cerca de 6 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 17 dias, depois da ruptura prevista em 10 dias).

### SKU00255 — Produto 255
- **Dados usados:** venda média 5,43/dia (últimos 30 dias); previsão usada 5,43/dia; disponível 57; em trânsito 0; lead time 12 dias; segurança 17 (calculado_estatistico); pedido mínimo 48; caixa com 1.
- **Regra aplicada:** Posição de estoque 57 (disponível 57 + em trânsito 0) no ou abaixo do ponto de pedido 82,2 (= 5,43/dia × 12 dias de lead time + 17 de segurança): comprar. Necessidade = 5,43/dia × 30 dias + 17 de segurança − 57 = 123; pedido mínimo 48 → 123; caixa com 1 → 123 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 33,55/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 10 dias). O mais rápido, Alfa, leva 12 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 25 dias, depois da ruptura prevista em 10 dias).

### SKU00468 — Produto 468
- **Dados usados:** venda média 4,37/dia (últimos 30 dias); previsão usada 6,84/dia; disponível 72; em trânsito 0; lead time 13 dias; segurança 19 (calculado_estatistico); pedido mínimo 14; caixa com 1.
- **Regra aplicada:** Posição de estoque 72 (disponível 72 + em trânsito 0) no ou abaixo do ponto de pedido 107,9 (= 6,84/dia × 13 dias de lead time + 19 de segurança): comprar. Necessidade = 6,84/dia × 30 dias + 19 de segurança − 72 = 152,1; pedido mínimo 14 → 153; caixa com 1 → 153 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 19,47/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 11 dias). O mais rápido, Alfa, leva 13 dias: falta de cerca de 2 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Beta (chega em 27 dias, depois da ruptura prevista em 11 dias).

### SKU00008 — Produto 8
- **Dados usados:** venda média 4,30/dia (últimos 30 dias); previsão usada 6,15/dia; disponível 80; em trânsito 0; lead time 21 dias; segurança 23 (calculado_estatistico); pedido mínimo 28; caixa com 1.
- **Regra aplicada:** Posição de estoque 80 (disponível 80 + em trânsito 0) no ou abaixo do ponto de pedido 152,2 (= 6,15/dia × 21 dias de lead time + 23 de segurança): comprar. Necessidade = 6,15/dia × 30 dias + 23 de segurança − 80 = 127,6; pedido mínimo 28 → 128; caixa com 1 → 128 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 36,22/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 13 dias). O mais rápido, Beta, leva 21 dias: falta de cerca de 8 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 27 dias, depois da ruptura prevista em 13 dias).

### SKU00168 — Produto 168
- **Dados usados:** venda média 7,33/dia (últimos 30 dias); previsão usada 8,79/dia; disponível 133; em trânsito 0; lead time 18 dias; segurança 21 (calculado_estatistico); pedido mínimo 9; caixa com 1.
- **Regra aplicada:** Posição de estoque 133 (disponível 133 + em trânsito 0) no ou abaixo do ponto de pedido 179,3 (= 8,79/dia × 18 dias de lead time + 21 de segurança): comprar. Necessidade = 8,79/dia × 30 dias + 21 de segurança − 133 = 151,8; pedido mínimo 9 → 152; caixa com 1 → 152 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 23,99/un, com impostos e frete; pagamento à vista).
- **Alerta:** Nenhum fornecedor chega antes da ruptura (estoque para 15 dias). O mais rápido, Beta, leva 18 dias: falta de cerca de 3 dias é provável. Negocie prazo ou busque fornecedor alternativo.
- **Alternativas descartadas:** Alfa (chega em 23 dias, depois da ruptura prevista em 15 dias).

### SKU00220 — Produto 220
- **Dados usados:** venda média 6,53/dia (últimos 30 dias); previsão usada 8,17/dia; disponível 51; em trânsito 0; lead time 5 dias; segurança 18 (calculado_estatistico); pedido mínimo 49; caixa com 1.
- **Regra aplicada:** Posição de estoque 51 (disponível 51 + em trânsito 0) no ou abaixo do ponto de pedido 58,8 (= 8,17/dia × 5 dias de lead time + 18 de segurança): comprar. Necessidade = 8,17/dia × 30 dias + 18 de segurança − 51 = 212; pedido mínimo 49 → 212; caixa com 1 → 212 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 43,73/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (chega em 7 dias, depois da ruptura prevista em 6 dias).

### SKU00119 — Produto 119
- **Dados usados:** venda média 7,20/dia (últimos 30 dias); previsão usada 7,20/dia; disponível 45; em trânsito 0; lead time 6 dias; segurança 20 (calculado_estatistico); pedido mínimo 13; caixa com 1.
- **Regra aplicada:** Posição de estoque 45 (disponível 45 + em trânsito 0) no ou abaixo do ponto de pedido 63,2 (= 7,2/dia × 6 dias de lead time + 20 de segurança): comprar. Necessidade = 7,2/dia × 30 dias + 20 de segurança − 45 = 191; pedido mínimo 13 → 191; caixa com 1 → 191 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 9,91/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (chega em 29 dias, depois da ruptura prevista em 6 dias).

### SKU00375 — Produto 375
- **Dados usados:** venda média 5,70/dia (últimos 30 dias); previsão usada 5,70/dia; disponível 37; em trânsito 0; lead time 6 dias; segurança 19 (calculado_estatistico); pedido mínimo 32; caixa com 1.
- **Regra aplicada:** Posição de estoque 37 (disponível 37 + em trânsito 0) no ou abaixo do ponto de pedido 53,2 (= 5,7/dia × 6 dias de lead time + 19 de segurança): comprar. Necessidade = 5,7/dia × 30 dias + 19 de segurança − 37 = 153; pedido mínimo 32 → 153; caixa com 1 → 153 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 20,12/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (custo total R$ 65.88/un, maior que R$ 20.12/un do escolhido).

### SKU00391 — Produto 391
- **Dados usados:** venda média 6,93/dia (últimos 30 dias); previsão usada 10,44/dia; disponível 71; em trânsito 0; lead time 5 dias; segurança 20 (calculado_estatistico); pedido mínimo 38; caixa com 1.
- **Regra aplicada:** Posição de estoque 71 (disponível 71 + em trânsito 0) no ou abaixo do ponto de pedido 72,2 (= 10,44/dia × 5 dias de lead time + 20 de segurança): comprar. Necessidade = 10,44/dia × 30 dias + 20 de segurança − 71 = 262,3; pedido mínimo 38 → 263; caixa com 1 → 263 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 40,44/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (chega em 26 dias, depois da ruptura prevista em 7 dias).

### SKU00181 — Produto 181
- **Dados usados:** venda média 6,90/dia (últimos 30 dias); previsão usada 7,76/dia; disponível 60; em trânsito 0; lead time 6 dias; segurança 21 (calculado_estatistico); pedido mínimo 23; caixa com 1.
- **Regra aplicada:** Posição de estoque 60 (disponível 60 + em trânsito 0) no ou abaixo do ponto de pedido 67,6 (= 7,76/dia × 6 dias de lead time + 21 de segurança): comprar. Necessidade = 7,76/dia × 30 dias + 21 de segurança − 60 = 193,9; pedido mínimo 23 → 194; caixa com 1 → 194 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 35,03/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (custo total R$ 50.61/un, maior que R$ 35.03/un do escolhido).

### SKU00356 — Produto 356
- **Dados usados:** venda média 7,13/dia (últimos 30 dias); previsão usada 7,13/dia; disponível 60; em trânsito 0; lead time 7 dias; segurança 22 (calculado_estatistico); pedido mínimo 36; caixa com 1.
- **Regra aplicada:** Posição de estoque 60 (disponível 60 + em trânsito 0) no ou abaixo do ponto de pedido 71,9 (= 7,13/dia × 7 dias de lead time + 22 de segurança): comprar. Necessidade = 7,13/dia × 30 dias + 22 de segurança − 60 = 176; pedido mínimo 36 → 176; caixa com 1 → 176 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 38,09/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (custo total R$ 75.39/un, maior que R$ 38.09/un do escolhido).

### SKU00433 — Produto 433
- **Dados usados:** venda média 5,30/dia (últimos 30 dias); previsão usada 5,30/dia; disponível 52; em trânsito 0; lead time 9 dias; segurança 24 (calculado_estatistico); pedido mínimo 42; caixa com 1.
- **Regra aplicada:** Posição de estoque 52 (disponível 52 + em trânsito 0) no ou abaixo do ponto de pedido 71,7 (= 5,3/dia × 9 dias de lead time + 24 de segurança): comprar. Necessidade = 5,3/dia × 30 dias + 24 de segurança − 52 = 131; pedido mínimo 42 → 131; caixa com 1 → 131 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 23,13/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (chega em 19 dias, depois da ruptura prevista em 10 dias).

### SKU00186 — Produto 186
- **Dados usados:** venda média 5,13/dia (últimos 30 dias); previsão usada 6,42/dia; disponível 66; em trânsito 0; lead time 10 dias; segurança 28 (calculado_estatistico); pedido mínimo 46; caixa com 1.
- **Regra aplicada:** Posição de estoque 66 (disponível 66 + em trânsito 0) no ou abaixo do ponto de pedido 92,2 (= 6,42/dia × 10 dias de lead time + 28 de segurança): comprar. Necessidade = 6,42/dia × 30 dias + 28 de segurança − 66 = 154,5; pedido mínimo 46 → 155; caixa com 1 → 155 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 37,85/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (chega em 12 dias, depois da ruptura prevista em 10 dias).

### SKU00349 — Produto 349
- **Dados usados:** venda média 6,10/dia (últimos 30 dias); previsão usada 6,10/dia; disponível 65; em trânsito 0; lead time 10 dias; segurança 24 (calculado_estatistico); pedido mínimo 15; caixa com 1.
- **Regra aplicada:** Posição de estoque 65 (disponível 65 + em trânsito 0) no ou abaixo do ponto de pedido 85 (= 6,1/dia × 10 dias de lead time + 24 de segurança): comprar. Necessidade = 6,1/dia × 30 dias + 24 de segurança − 65 = 142; pedido mínimo 15 → 142; caixa com 1 → 142 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 64,70/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (custo total R$ 65.20/un, maior que R$ 64.70/un do escolhido).

### SKU00082 — Produto 82
- **Dados usados:** venda média 5,73/dia (últimos 30 dias); previsão usada 5,73/dia; disponível 64; em trânsito 0; lead time 8 dias; segurança 23 (calculado_estatistico); pedido mínimo 42; caixa com 1.
- **Regra aplicada:** Posição de estoque 64 (disponível 64 + em trânsito 0) no ou abaixo do ponto de pedido 68,9 (= 5,73/dia × 8 dias de lead time + 23 de segurança): comprar. Necessidade = 5,73/dia × 30 dias + 23 de segurança − 64 = 131; pedido mínimo 42 → 131; caixa com 1 → 131 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 30,54/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (chega em 19 dias, depois da ruptura prevista em 11 dias).

### SKU00229 — Produto 229
- **Dados usados:** venda média 5,80/dia (últimos 30 dias); previsão usada 5,80/dia; disponível 70; em trânsito 0; lead time 11 dias; segurança 25 (calculado_estatistico); pedido mínimo 41; caixa com 1.
- **Regra aplicada:** Posição de estoque 70 (disponível 70 + em trânsito 0) no ou abaixo do ponto de pedido 88,8 (= 5,8/dia × 11 dias de lead time + 25 de segurança): comprar. Necessidade = 5,8/dia × 30 dias + 25 de segurança − 70 = 129; pedido mínimo 41 → 129; caixa com 1 → 129 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 45,42/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (chega em 16 dias, depois da ruptura prevista em 12 dias).

### SKU00198 — Produto 198
- **Dados usados:** venda média 7,93/dia (últimos 30 dias); previsão usada 10,96/dia; disponível 135; em trânsito 0; lead time 12 dias; segurança 30 (calculado_estatistico); pedido mínimo 1; caixa com 1.
- **Regra aplicada:** Posição de estoque 135 (disponível 135 + em trânsito 0) no ou abaixo do ponto de pedido 161,5 (= 10,96/dia × 12 dias de lead time + 30 de segurança): comprar. Necessidade = 10,96/dia × 30 dias + 30 de segurança − 135 = 223,7; pedido mínimo 1 → 224; caixa com 1 → 224 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 29,49/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (custo total R$ 54.72/un, maior que R$ 29.49/un do escolhido).

### SKU00338 — Produto 338
- **Dados usados:** venda média 5,90/dia (últimos 30 dias); previsão usada 6,10/dia; disponível 81; em trânsito 0; lead time 12 dias; segurança 29 (calculado_estatistico); pedido mínimo 34; caixa com 1.
- **Regra aplicada:** Posição de estoque 81 (disponível 81 + em trânsito 0) no ou abaixo do ponto de pedido 102,2 (= 6,1/dia × 12 dias de lead time + 29 de segurança): comprar. Necessidade = 6,1/dia × 30 dias + 29 de segurança − 81 = 131; pedido mínimo 34 → 132; caixa com 1 → 132 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 66,09/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (chega em 15 dias, depois da ruptura prevista em 13 dias).

### SKU00051 — Produto 51
- **Dados usados:** venda média 5,27/dia (últimos 30 dias); previsão usada 5,27/dia; disponível 77; em trânsito 0; lead time 14 dias; segurança 28 (calculado_estatistico); pedido mínimo 5; caixa com 1.
- **Regra aplicada:** Posição de estoque 77 (disponível 77 + em trânsito 0) no ou abaixo do ponto de pedido 101,7 (= 5,27/dia × 14 dias de lead time + 28 de segurança): comprar. Necessidade = 5,27/dia × 30 dias + 28 de segurança − 77 = 109; pedido mínimo 5 → 109; caixa com 1 → 109 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 18,76/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (custo total R$ 39.39/un, maior que R$ 18.76/un do escolhido).

### SKU00110 — Produto 110
- **Dados usados:** venda média 5,50/dia (últimos 30 dias); previsão usada 6,75/dia; disponível 110; em trânsito 0; lead time 14 dias; segurança 28 (calculado_estatistico); pedido mínimo 12; caixa com 1.
- **Regra aplicada:** Posição de estoque 110 (disponível 110 + em trânsito 0) no ou abaixo do ponto de pedido 122,5 (= 6,75/dia × 14 dias de lead time + 28 de segurança): comprar. Necessidade = 6,75/dia × 30 dias + 28 de segurança − 110 = 120,5; pedido mínimo 12 → 121; caixa com 1 → 121 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 29,40/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (chega em 29 dias, depois da ruptura prevista em 16 dias).

### SKU00153 — Produto 153
- **Dados usados:** venda média 7,03/dia (últimos 30 dias); previsão usada 7,03/dia; disponível 117; em trânsito 0; lead time 16 dias; segurança 31 (calculado_estatistico); pedido mínimo 6; caixa com 1.
- **Regra aplicada:** Posição de estoque 117 (disponível 117 + em trânsito 0) no ou abaixo do ponto de pedido 143,5 (= 7,03/dia × 16 dias de lead time + 31 de segurança): comprar. Necessidade = 7,03/dia × 30 dias + 31 de segurança − 117 = 125; pedido mínimo 6 → 125; caixa com 1 → 125 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 72,80/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (chega em 18 dias, depois da ruptura prevista em 17 dias).

### SKU00345 — Produto 345
- **Dados usados:** venda média 6,03/dia (últimos 30 dias); previsão usada 6,03/dia; disponível 102; em trânsito 0; lead time 15 dias; segurança 28 (calculado_estatistico); pedido mínimo 24; caixa com 1.
- **Regra aplicada:** Posição de estoque 102 (disponível 102 + em trânsito 0) no ou abaixo do ponto de pedido 118,5 (= 6,03/dia × 15 dias de lead time + 28 de segurança): comprar. Necessidade = 6,03/dia × 30 dias + 28 de segurança − 102 = 107; pedido mínimo 24 → 107; caixa com 1 → 107 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 69,64/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (chega em 18 dias, depois da ruptura prevista em 17 dias).

### SKU00449 — Produto 449
- **Dados usados:** venda média 6,43/dia (últimos 30 dias); previsão usada 6,43/dia; disponível 114; em trânsito 0; lead time 14 dias; segurança 26 (calculado_estatistico); pedido mínimo 22; caixa com 1.
- **Regra aplicada:** Posição de estoque 114 (disponível 114 + em trânsito 0) no ou abaixo do ponto de pedido 116,1 (= 6,43/dia × 14 dias de lead time + 26 de segurança): comprar. Necessidade = 6,43/dia × 30 dias + 26 de segurança − 114 = 105; pedido mínimo 22 → 105; caixa com 1 → 105 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 46,02/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (chega em 18 dias, depois da ruptura prevista em 18 dias).

### SKU00215 — Produto 215
- **Dados usados:** venda média 5,63/dia (últimos 30 dias); previsão usada 5,71/dia; disponível 108; em trânsito 0; lead time 15 dias; segurança 28 (calculado_estatistico); pedido mínimo 31; caixa com 1.
- **Regra aplicada:** Posição de estoque 108 (disponível 108 + em trânsito 0) no ou abaixo do ponto de pedido 113,7 (= 5,71/dia × 15 dias de lead time + 28 de segurança): comprar. Necessidade = 5,71/dia × 30 dias + 28 de segurança − 108 = 91,4; pedido mínimo 31 → 92; caixa com 1 → 92 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 74,97/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (chega em 28 dias, depois da ruptura prevista em 19 dias).

### SKU00370 — Produto 370
- **Dados usados:** venda média 6,40/dia (últimos 30 dias); previsão usada 7,07/dia; disponível 134; em trânsito 0; lead time 15 dias; segurança 30 (calculado_estatistico); pedido mínimo 47; caixa com 1.
- **Regra aplicada:** Posição de estoque 134 (disponível 134 + em trânsito 0) no ou abaixo do ponto de pedido 136,1 (= 7,07/dia × 15 dias de lead time + 30 de segurança): comprar. Necessidade = 7,07/dia × 30 dias + 30 de segurança − 134 = 108,1; pedido mínimo 47 → 109; caixa com 1 → 109 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 8,82/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (custo total R$ 24.32/un, maior que R$ 8.82/un do escolhido).

### SKU00348 — Produto 348
- **Dados usados:** venda média 3,73/dia (últimos 30 dias); previsão usada 3,73/dia; disponível 72; em trânsito 0; lead time 15 dias; segurança 29 (calculado_estatistico); pedido mínimo 23; caixa com 1.
- **Regra aplicada:** Posição de estoque 72 (disponível 72 + em trânsito 0) no ou abaixo do ponto de pedido 85 (= 3,73/dia × 15 dias de lead time + 29 de segurança): comprar. Necessidade = 3,73/dia × 30 dias + 29 de segurança − 72 = 69; pedido mínimo 23 → 69; caixa com 1 → 69 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 20,04/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (custo total R$ 39.79/un, maior que R$ 20.04/un do escolhido).

### SKU00052 — Produto 52
- **Dados usados:** venda média 6,60/dia (últimos 30 dias); previsão usada 6,88/dia; disponível 145; em trânsito 0; lead time 18 dias; segurança 35 (calculado_estatistico); pedido mínimo 39; caixa com 1.
- **Regra aplicada:** Posição de estoque 145 (disponível 145 + em trânsito 0) no ou abaixo do ponto de pedido 158,9 (= 6,88/dia × 18 dias de lead time + 35 de segurança): comprar. Necessidade = 6,88/dia × 30 dias + 35 de segurança − 145 = 96,5; pedido mínimo 39 → 97; caixa com 1 → 97 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 52,73/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (chega em 26 dias, depois da ruptura prevista em 21 dias).

### SKU00300 — Produto 300
- **Dados usados:** venda média 6,43/dia (últimos 30 dias); previsão usada 6,84/dia; disponível 145; em trânsito 0; lead time 17 dias; segurança 31 (calculado_estatistico); pedido mínimo 40; caixa com 1.
- **Regra aplicada:** Posição de estoque 145 (disponível 145 + em trânsito 0) no ou abaixo do ponto de pedido 147,4 (= 6,84/dia × 17 dias de lead time + 31 de segurança): comprar. Necessidade = 6,84/dia × 30 dias + 31 de segurança − 145 = 91,3; pedido mínimo 40 → 92; caixa com 1 → 92 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 51,33/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (custo total R$ 76.16/un, maior que R$ 51.33/un do escolhido).

### SKU00187 — Produto 187
- **Dados usados:** venda média 6,10/dia (últimos 30 dias); previsão usada 7,01/dia; disponível 152; em trânsito 0; lead time 18 dias; segurança 33 (calculado_estatistico); pedido mínimo 49; caixa com 1.
- **Regra aplicada:** Posição de estoque 152 (disponível 152 + em trânsito 0) no ou abaixo do ponto de pedido 159,1 (= 7,01/dia × 18 dias de lead time + 33 de segurança): comprar. Necessidade = 7,01/dia × 30 dias + 33 de segurança − 152 = 91,2; pedido mínimo 49 → 92; caixa com 1 → 92 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 26,07/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (chega em 26 dias, depois da ruptura prevista em 22 dias).

### SKU00021 — Produto 21
- **Dados usados:** venda média 6,07/dia (últimos 30 dias); previsão usada 6,07/dia; disponível 148; em trânsito 0; lead time 20 dias; segurança 35 (calculado_estatistico); pedido mínimo 5; caixa com 1.
- **Regra aplicada:** Posição de estoque 148 (disponível 148 + em trânsito 0) no ou abaixo do ponto de pedido 156,3 (= 6,07/dia × 20 dias de lead time + 35 de segurança): comprar. Necessidade = 6,07/dia × 30 dias + 35 de segurança − 148 = 69; pedido mínimo 5 → 69; caixa com 1 → 69 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 59,43/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (chega em 27 dias, depois da ruptura prevista em 24 dias).

### SKU00392 — Produto 392
- **Dados usados:** venda média 5,70/dia (últimos 30 dias); previsão usada 5,95/dia; disponível 146; em trânsito 0; lead time 23 dias; segurança 38 (calculado_estatistico); pedido mínimo 46; caixa com 1.
- **Regra aplicada:** Posição de estoque 146 (disponível 146 + em trânsito 0) no ou abaixo do ponto de pedido 174,9 (= 5,95/dia × 23 dias de lead time + 38 de segurança): comprar. Necessidade = 5,95/dia × 30 dias + 38 de segurança − 146 = 70,5; pedido mínimo 46 → 71; caixa com 1 → 71 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 41,89/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (custo total R$ 51.48/un, maior que R$ 41.89/un do escolhido).

### SKU00329 — Produto 329
- **Dados usados:** venda média 7,13/dia (últimos 30 dias); previsão usada 8,78/dia; disponível 221; em trânsito 0; lead time 24 dias; segurança 37 (calculado_estatistico); pedido mínimo 4; caixa com 1.
- **Regra aplicada:** Posição de estoque 221 (disponível 221 + em trânsito 0) no ou abaixo do ponto de pedido 247,7 (= 8,78/dia × 24 dias de lead time + 37 de segurança): comprar. Necessidade = 8,78/dia × 30 dias + 37 de segurança − 221 = 79,4; pedido mínimo 4 → 80; caixa com 1 → 80 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 6,19/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (custo total R$ 42.07/un, maior que R$ 6.19/un do escolhido).

### SKU00287 — Produto 287
- **Dados usados:** venda média 8,50/dia (últimos 30 dias); previsão usada 9,02/dia; disponível 228; em trânsito 0; lead time 24 dias; segurança 42 (calculado_estatistico); pedido mínimo 22; caixa com 1.
- **Regra aplicada:** Posição de estoque 228 (disponível 228 + em trânsito 0) no ou abaixo do ponto de pedido 258,4 (= 9,02/dia × 24 dias de lead time + 42 de segurança): comprar. Necessidade = 9,02/dia × 30 dias + 42 de segurança − 228 = 84,5; pedido mínimo 22 → 85; caixa com 1 → 85 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 9,73/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (chega em 26 dias, depois da ruptura prevista em 25 dias).

### SKU00067 — Produto 67
- **Dados usados:** venda média 5,63/dia (últimos 30 dias); previsão usada 5,63/dia; disponível 148; em trânsito 0; lead time 22 dias; segurança 34 (calculado_estatistico); pedido mínimo 42; caixa com 1.
- **Regra aplicada:** Posição de estoque 148 (disponível 148 + em trânsito 0) no ou abaixo do ponto de pedido 157,9 (= 5,63/dia × 22 dias de lead time + 34 de segurança): comprar. Necessidade = 5,63/dia × 30 dias + 34 de segurança − 148 = 55; pedido mínimo 42 → 55; caixa com 1 → 55 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 32,92/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (chega em 27 dias, depois da ruptura prevista em 26 dias).

### SKU00276 — Produto 276
- **Dados usados:** venda média 5,27/dia (últimos 30 dias); previsão usada 7,01/dia; disponível 186; em trânsito 0; lead time 23 dias; segurança 34 (calculado_estatistico); pedido mínimo 43; caixa com 1.
- **Regra aplicada:** Posição de estoque 186 (disponível 186 + em trânsito 0) no ou abaixo do ponto de pedido 195,2 (= 7,01/dia × 23 dias de lead time + 34 de segurança): comprar. Necessidade = 7,01/dia × 30 dias + 34 de segurança − 186 = 58,3; pedido mínimo 43 → 59; caixa com 1 → 59 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 6,80/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (chega em 28 dias, depois da ruptura prevista em 27 dias).

### SKU00200 — Produto 200
- **Dados usados:** venda média 5,50/dia (últimos 30 dias); previsão usada 5,50/dia; disponível 146; em trânsito 0; lead time 26 dias; segurança 42 (calculado_estatistico); pedido mínimo 14; caixa com 1.
- **Regra aplicada:** Posição de estoque 146 (disponível 146 + em trânsito 0) no ou abaixo do ponto de pedido 185 (= 5,5/dia × 26 dias de lead time + 42 de segurança): comprar. Necessidade = 5,5/dia × 30 dias + 42 de segurança − 146 = 61; pedido mínimo 14 → 61; caixa com 1 → 61 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 15,40/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (chega em 27 dias, depois da ruptura prevista em 27 dias).

### SKU00019 — Produto 19
- **Dados usados:** venda média 5,73/dia (últimos 30 dias); previsão usada 6,72/dia; disponível 180; em trânsito 0; lead time 24 dias; segurança 34 (calculado_estatistico); pedido mínimo 32; caixa com 1.
- **Regra aplicada:** Posição de estoque 180 (disponível 180 + em trânsito 0) no ou abaixo do ponto de pedido 195,3 (= 6,72/dia × 24 dias de lead time + 34 de segurança): comprar. Necessidade = 6,72/dia × 30 dias + 34 de segurança − 180 = 55,7; pedido mínimo 32 → 56; caixa com 1 → 56 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 26,61/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (custo total R$ 44.95/un, maior que R$ 26.61/un do escolhido).

### SKU00228 — Produto 228
- **Dados usados:** venda média 7,20/dia (últimos 30 dias); previsão usada 7,87/dia; disponível 218; em trânsito 0; lead time 23 dias; segurança 38 (calculado_estatistico); pedido mínimo 41; caixa com 1.
- **Regra aplicada:** Posição de estoque 218 (disponível 218 + em trânsito 0) no ou abaixo do ponto de pedido 218,9 (= 7,87/dia × 23 dias de lead time + 38 de segurança): comprar. Necessidade = 7,87/dia × 30 dias + 38 de segurança − 218 = 56; pedido mínimo 41 → 56; caixa com 1 → 56 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 17,60/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (custo total R$ 69.56/un, maior que R$ 17.60/un do escolhido).

### SKU00179 — Produto 179
- **Dados usados:** venda média 6,03/dia (últimos 30 dias); previsão usada 7,15/dia; disponível 200; em trânsito 0; lead time 25 dias; segurança 40 (calculado_estatistico); pedido mínimo 47; caixa com 1.
- **Regra aplicada:** Posição de estoque 200 (disponível 200 + em trânsito 0) no ou abaixo do ponto de pedido 218,6 (= 7,15/dia × 25 dias de lead time + 40 de segurança): comprar. Necessidade = 7,15/dia × 30 dias + 40 de segurança − 200 = 54,4; pedido mínimo 47 → 55; caixa com 1 → 55 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 17,27/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (custo total R$ 20.58/un, maior que R$ 17.27/un do escolhido).

### SKU00120 — Produto 120
- **Dados usados:** venda média 6,00/dia (últimos 30 dias); previsão usada 6,00/dia; disponível 175; em trânsito 0; lead time 24 dias; segurança 38 (calculado_estatistico); pedido mínimo 16; caixa com 1.
- **Regra aplicada:** Posição de estoque 175 (disponível 175 + em trânsito 0) no ou abaixo do ponto de pedido 182 (= 6/dia × 24 dias de lead time + 38 de segurança): comprar. Necessidade = 6/dia × 30 dias + 38 de segurança − 175 = 43; pedido mínimo 16 → 43; caixa com 1 → 43 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 8,82/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (custo total R$ 33.84/un, maior que R$ 8.82/un do escolhido).

### SKU00265 — Produto 265
- **Dados usados:** venda média 7,80/dia (últimos 30 dias); previsão usada 7,80/dia; disponível 232; em trânsito 0; lead time 28 dias; segurança 46 (calculado_estatistico); pedido mínimo 29; caixa com 1.
- **Regra aplicada:** Posição de estoque 232 (disponível 232 + em trânsito 0) no ou abaixo do ponto de pedido 264,4 (= 7,8/dia × 28 dias de lead time + 46 de segurança): comprar. Necessidade = 7,8/dia × 30 dias + 46 de segurança − 232 = 48; pedido mínimo 29 → 48; caixa com 1 → 48 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 5,35/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (custo total R$ 74.29/un, maior que R$ 5.35/un do escolhido).

### SKU00234 — Produto 234
- **Dados usados:** venda média 6,53/dia (últimos 30 dias); previsão usada 6,53/dia; disponível 197; em trânsito 0; lead time 26 dias; segurança 42 (calculado_estatistico); pedido mínimo 7; caixa com 1.
- **Regra aplicada:** Posição de estoque 197 (disponível 197 + em trânsito 0) no ou abaixo do ponto de pedido 211,9 (= 6,53/dia × 26 dias de lead time + 42 de segurança): comprar. Necessidade = 6,53/dia × 30 dias + 42 de segurança − 197 = 41; pedido mínimo 7 → 41; caixa com 1 → 41 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 54,02/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (custo total R$ 79.28/un, maior que R$ 54.02/un do escolhido).

### SKU00108 — Produto 108
- **Dados usados:** venda média 5,90/dia (últimos 30 dias); previsão usada 5,90/dia; disponível 188; em trânsito 0; lead time 29 dias; segurança 41 (calculado_estatistico); pedido mínimo 32; caixa com 1.
- **Regra aplicada:** Posição de estoque 188 (disponível 188 + em trânsito 0) no ou abaixo do ponto de pedido 212,1 (= 5,9/dia × 29 dias de lead time + 41 de segurança): comprar. Necessidade = 5,9/dia × 30 dias + 41 de segurança − 188 = 30; pedido mínimo 32 → 32; caixa com 1 → 32 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 30,75/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (custo total R$ 39.00/un, maior que R$ 30.75/un do escolhido).

### SKU00448 — Produto 448
- **Dados usados:** venda média 5,67/dia (últimos 30 dias); previsão usada 6,04/dia; disponível 208; em trânsito 0; lead time 29 dias; segurança 40 (calculado_estatistico); pedido mínimo 49; caixa com 1.
- **Regra aplicada:** Posição de estoque 208 (disponível 208 + em trânsito 0) no ou abaixo do ponto de pedido 215,2 (= 6,04/dia × 29 dias de lead time + 40 de segurança): comprar. Necessidade = 6,04/dia × 30 dias + 40 de segurança − 208 = 13,2; pedido mínimo 49 → 49; caixa com 1 → 49 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 8,18/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (custo total R$ 74.69/un, maior que R$ 8.18/un do escolhido).

### SKU00393 — Produto 393
- **Dados usados:** venda média 6,67/dia (últimos 30 dias); previsão usada 6,88/dia; disponível 239; em trânsito 0; lead time 29 dias; segurança 46 (calculado_estatistico); pedido mínimo 37; caixa com 1.
- **Regra aplicada:** Posição de estoque 239 (disponível 239 + em trânsito 0) no ou abaixo do ponto de pedido 245,6 (= 6,88/dia × 29 dias de lead time + 46 de segurança): comprar. Necessidade = 6,88/dia × 30 dias + 46 de segurança − 239 = 13,4; pedido mínimo 37 → 37; caixa com 1 → 37 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 10,39/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (custo total R$ 50.15/un, maior que R$ 10.39/un do escolhido).

### SKU00413 — Produto 413
- **Dados usados:** venda média 7,07/dia (últimos 30 dias); previsão usada 8,83/dia; disponível 52; em trânsito 0; lead time 5 dias; segurança 16 (calculado_estatistico); pedido mínimo 42; caixa com 1.
- **Regra aplicada:** Posição de estoque 52 (disponível 52 + em trânsito 0) no ou abaixo do ponto de pedido 60,2 (= 8,83/dia × 5 dias de lead time + 16 de segurança): comprar. Necessidade = 8,83/dia × 30 dias + 16 de segurança − 52 = 229; pedido mínimo 42 → 229; caixa com 1 → 229 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 16,65/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (chega em 17 dias, depois da ruptura prevista em 6 dias).

### SKU00461 — Produto 461
- **Dados usados:** venda média 7,23/dia (últimos 30 dias); previsão usada 8,39/dia; disponível 56; em trânsito 0; lead time 6 dias; segurança 15 (calculado_estatistico); pedido mínimo 45; caixa com 1.
- **Regra aplicada:** Posição de estoque 56 (disponível 56 + em trânsito 0) no ou abaixo do ponto de pedido 65,4 (= 8,39/dia × 6 dias de lead time + 15 de segurança): comprar. Necessidade = 8,39/dia × 30 dias + 15 de segurança − 56 = 210,8; pedido mínimo 45 → 211; caixa com 1 → 211 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 30,70/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (chega em 23 dias, depois da ruptura prevista em 7 dias).

### SKU00038 — Produto 38
- **Dados usados:** venda média 7,27/dia (últimos 30 dias); previsão usada 7,27/dia; disponível 110; em trânsito 0; lead time 14 dias; segurança 20 (calculado_estatistico); pedido mínimo 49; caixa com 1.
- **Regra aplicada:** Posição de estoque 110 (disponível 110 + em trânsito 0) no ou abaixo do ponto de pedido 121,7 (= 7,27/dia × 14 dias de lead time + 20 de segurança): comprar. Necessidade = 7,27/dia × 30 dias + 20 de segurança − 110 = 128; pedido mínimo 49 → 128; caixa com 1 → 128 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 70,94/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (chega em 23 dias, depois da ruptura prevista em 15 dias).

### SKU00497 — Produto 497
- **Dados usados:** venda média 6,60/dia (últimos 30 dias); previsão usada 8,91/dia; disponível 149; em trânsito 0; lead time 16 dias; segurança 26 (calculado_estatistico); pedido mínimo 15; caixa com 1.
- **Regra aplicada:** Posição de estoque 149 (disponível 149 + em trânsito 0) no ou abaixo do ponto de pedido 168,5 (= 8,91/dia × 16 dias de lead time + 26 de segurança): comprar. Necessidade = 8,91/dia × 30 dias + 26 de segurança − 149 = 144,3; pedido mínimo 15 → 145; caixa com 1 → 145 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 9,55/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (chega em 28 dias, depois da ruptura prevista em 17 dias).

### SKU00166 — Produto 166
- **Dados usados:** venda média 6,40/dia (últimos 30 dias); previsão usada 6,40/dia; disponível 128; em trânsito 0; lead time 19 dias; segurança 27 (calculado_estatistico); pedido mínimo 4; caixa com 1.
- **Regra aplicada:** Posição de estoque 128 (disponível 128 + em trânsito 0) no ou abaixo do ponto de pedido 148,6 (= 6,4/dia × 19 dias de lead time + 27 de segurança): comprar. Necessidade = 6,4/dia × 30 dias + 27 de segurança − 128 = 91; pedido mínimo 4 → 91; caixa com 1 → 91 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 15,33/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (custo total R$ 76.47/un, maior que R$ 15.33/un do escolhido).

### SKU00434 — Produto 434
- **Dados usados:** venda média 6,03/dia (últimos 30 dias); previsão usada 6,94/dia; disponível 173; em trânsito 0; lead time 21 dias; segurança 29 (calculado_estatistico); pedido mínimo 49; caixa com 1.
- **Regra aplicada:** Posição de estoque 173 (disponível 173 + em trânsito 0) no ou abaixo do ponto de pedido 174,7 (= 6,94/dia × 21 dias de lead time + 29 de segurança): comprar. Necessidade = 6,94/dia × 30 dias + 29 de segurança − 173 = 64,1; pedido mínimo 49 → 65; caixa com 1 → 65 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 16,29/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (custo total R$ 56.97/un, maior que R$ 16.29/un do escolhido).

### SKU00072 — Produto 72
- **Dados usados:** venda média 5,73/dia (últimos 30 dias); previsão usada 5,73/dia; disponível 185; em trânsito 0; lead time 28 dias; segurança 36 (calculado_estatistico); pedido mínimo 49; caixa com 1.
- **Regra aplicada:** Posição de estoque 185 (disponível 185 + em trânsito 0) no ou abaixo do ponto de pedido 196,5 (= 5,73/dia × 28 dias de lead time + 36 de segurança): comprar. Necessidade = 5,73/dia × 30 dias + 36 de segurança − 185 = 23; pedido mínimo 49 → 49; caixa com 1 → 49 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 46,70/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (custo total R$ 67.72/un, maior que R$ 46.70/un do escolhido).

### SKU00480 — Produto 480
- **Dados usados:** venda média 6,53/dia (últimos 30 dias); previsão usada 8,17/dia; disponível 115; em trânsito 0; lead time 14 dias; segurança 17 (calculado_estatistico); pedido mínimo 25; caixa com 1.
- **Regra aplicada:** Posição de estoque 115 (disponível 115 + em trânsito 0) no ou abaixo do ponto de pedido 131,3 (= 8,17/dia × 14 dias de lead time + 17 de segurança): comprar. Necessidade = 8,17/dia × 30 dias + 17 de segurança − 115 = 147; pedido mínimo 25 → 147; caixa com 1 → 147 unidades.
- **Fornecedor escolhido:** Beta (custo total R$ 16,39/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Alfa (custo total R$ 24.30/un, maior que R$ 16.39/un do escolhido).

### SKU00238 — Produto 238
- **Dados usados:** venda média 6,03/dia (últimos 30 dias); previsão usada 8,58/dia; disponível 123; em trânsito 0; lead time 14 dias; segurança 19 (calculado_estatistico); pedido mínimo 41; caixa com 1.
- **Regra aplicada:** Posição de estoque 123 (disponível 123 + em trânsito 0) no ou abaixo do ponto de pedido 139,1 (= 8,58/dia × 14 dias de lead time + 19 de segurança): comprar. Necessidade = 8,58/dia × 30 dias + 19 de segurança − 123 = 153,4; pedido mínimo 41 → 154; caixa com 1 → 154 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 58,29/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (chega em 16 dias, depois da ruptura prevista em 14 dias).

### SKU00262 — Produto 262
- **Dados usados:** venda média 5,90/dia (últimos 30 dias); previsão usada 5,94/dia; disponível 119; em trânsito 0; lead time 17 dias; segurança 19 (calculado_estatistico); pedido mínimo 36; caixa com 1.
- **Regra aplicada:** Posição de estoque 119 (disponível 119 + em trânsito 0) no ou abaixo do ponto de pedido 120 (= 5,94/dia × 17 dias de lead time + 19 de segurança): comprar. Necessidade = 5,94/dia × 30 dias + 19 de segurança − 119 = 78,3; pedido mínimo 36 → 79; caixa com 1 → 79 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 34,18/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (chega em 26 dias, depois da ruptura prevista em 20 dias).

### SKU00139 — Produto 139
- **Dados usados:** venda média 6,60/dia (últimos 30 dias); previsão usada 7,99/dia; disponível 174; em trânsito 0; lead time 21 dias; segurança 22 (calculado_estatistico); pedido mínimo 34; caixa com 1.
- **Regra aplicada:** Posição de estoque 174 (disponível 174 + em trânsito 0) no ou abaixo do ponto de pedido 189,8 (= 7,99/dia × 21 dias de lead time + 22 de segurança): comprar. Necessidade = 7,99/dia × 30 dias + 22 de segurança − 174 = 87,7; pedido mínimo 34 → 88; caixa com 1 → 88 unidades.
- **Fornecedor escolhido:** Alfa (custo total R$ 17,97/un, com impostos e frete; pagamento à vista).
- **Alternativas descartadas:** Beta (chega em 24 dias, depois da ruptura prevista em 22 dias).