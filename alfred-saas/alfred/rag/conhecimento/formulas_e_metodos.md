# Fórmulas e métodos de estoque de segurança (explicação, não código)

> Fonte: aba "Guia", seções 4 e 5. Isto é conhecimento para a IA
> **explicar o porquê** de um número (nunca para recalculá-lo — o valor
> sempre vem de `alfred.engine`, nunca é refeito a partir deste texto).

## Encadeamento das contas (exemplo real: Jogo de Panelas)

1. Venda/dia do trimestre = vendas do trimestre ÷ dias do trimestre.
   Ex.: 340 un no T4 ÷ 92 dias = 3,70 un/dia.
2. VMD anual = total 12 meses ÷ dias do ano. Ex.: 1.055 ÷ 365 = 2,89 un/dia.
3. VMD de planejamento = peso × VMD do trimestre mais recente + (1 − peso) × VMD anual.
   Ex.: 50% × 3,70 + 50% × 2,89 = 3,29 un/dia.
4. Estoque disponível = estoque atual + em trânsito.
5. Cobertura (dias) = disponível ÷ VMD de planejamento.
6. Ponto de pedido = VMD × lead time + estoque de segurança.
7. Estoque alvo = VMD × (lead time + ciclo de compra) + estoque de segurança.
8. Sugestão de compra = se disponível ≤ ponto de pedido, arredondar
   (alvo − disponível) para cima no múltiplo de embalagem (e, no motor
   do Alfred, também no pedido mínimo do fornecedor — a planilha original
   só aplicava o múltiplo).
9. Data de ruptura = data da análise + cobertura.

## Métodos de estoque de segurança (do mais simples ao mais completo)

| Método | Fórmula | Quando usar |
| --- | --- | --- |
| Simples (dias fixos) | ES = VMD × N dias de proteção | Começo de operação, poucos dados. |
| Máx-Média (fallback do Alfred) | ES = (venda máx/dia × lead time máx) − (VMD × lead time médio) | Só há vendas agregadas (trimestre/mês); protege contra pico de venda e atraso ao mesmo tempo. |
| Estatístico (regra do Alfred) | ES = Z × desvio-padrão da demanda diária × √lead time | Há venda diária por SKU; Z por nível de serviço: 90%=1,28 · 95%=1,65 · 97,5%=1,96 · 99%=2,33. |
| Estatístico completo (não implementado) | ES = Z × √(lead time × σ²demanda + VMD² × σ²lead time) | Quando o lead time do fornecedor também varia muito (ex.: importados) — candidato a melhoria futura, registrado também em CLAUDE.md. |

## EOQ (Lote Econômico de Compra)

`EOQ = √(2 × demanda anual × custo por pedido ÷ custo anual de armazenagem por unidade)`.
Usar como referência de comparação: se a quantidade sugerida pelo motor
for bem menor que o EOQ, pode valer pedir mais e fazer menos pedidos
(frete/pedido caro compensa lote maior). Já implementado em
`alfred.engine.formulas.calcular_lote_economico_compra`, mas ainda não
ligado a nenhuma recomendação automática — é informação de apoio, a
decisão continua sendo da pessoa.

## Fontes citadas na planilha (para a IA citar a origem quando usar este material)

- Conta Azul — Ponto de pedido e estoque de segurança: contaazul.com/blog/como-calcular-ponto-de-pedido-e-estoque-de-seguranca
- FM2S — Curva ABC no Excel: fm2s.com.br/blog/curva-abc-o-que-e-para-que-serve
- Beancount — Estoque de segurança, ponto de reposição e EOQ: beancount.io/pt/blog/2026/09/28/safety-stock-reorder-point-eoq-inventory-formulas-guide
- IoSCM — Safety stock com desvio padrão: ioscm.com/?p=9981
- ShipBob — Reorder quantity formula: shipbob.com/au/blog/reorder-quantity-formula
