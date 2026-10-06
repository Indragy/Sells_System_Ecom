# Precificação reversa (margem desejada → preço de venda)

> Fonte: aba "Guia", seção 7. Isto é a especificação de uma
> funcionalidade AINDA NÃO implementada no motor (candidato a fase
> futura — ver CLAUDE.md, "Precificação / Custos Operacionais /
> Simulador"). Guardado aqui como conhecimento de domínio e como
> especificação pronta para quando essa fase for priorizada.

**A lógica**: em vez de "custo × 2", parte-se do lucro desejado e
calcula-se o preço que, depois de pagar tudo (comissão do canal,
imposto, frete, embalagem, despesas fixas rateadas), deixa exatamente
essa margem no bolso.

| Peça da conta | Fórmula | Exemplo (Jogo de Panelas, ML Clássico) |
| --- | --- | --- |
| Custo de aquisição | custo do produto × (1 + frete de entrada % + impostos na compra %) | R$ 89,90 × 1,03 = R$ 92,60 |
| Custos em R$ por unidade | aquisição + embalagem + taxa fixa do canal + frete grátis (se a faixa exigir) | 92,60 + 1,80 + 0 + 22,00 = R$ 116,40 |
| Soma dos percentuais | despesas % (imposto, ads, devolução, financeiro, fixas rateadas) + comissão % + margem % | 26,1% + 13% + 15% = 54,1% |
| **Preço de venda** (markup divisor) | custos em R$ ÷ (1 − soma dos percentuais) | 116,40 ÷ (1 − 0,541) = **R$ 253,73** |
| Preço mínimo | mesma fórmula com margem = 0% | abaixo dele, cada venda dá prejuízo |

**Por que não usar "custo + 15%"**: 15% sobre o custo não é 15% de
lucro, porque a comissão e o imposto são cobrados sobre o PREÇO, não
sobre o custo. A conta certa divide pelo `(1 − %)`, nunca multiplica
pelo custo direto.

**Faixas de taxa**: no Mercado Livre e na Shopee a comissão e a taxa
fixa mudam conforme o preço (ver `alfred/reference_data/canais_e_taxas.json`)
— a lógica correta testa todas as faixas do canal e escolhe o menor
preço que ainda entrega a margem desejada (ex.: às vezes vale ficar em
R$79,00 em vez de R$78,90, por causa de uma faixa de taxa diferente).
