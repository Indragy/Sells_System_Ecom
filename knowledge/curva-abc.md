---
id: curva-abc
tema: estoque
marketplace: geral
fonte: texto próprio do Alfred (revisão de data/conhecimento/gestao-estoque.md)
licenca: proprietária (Alfred)
versao: 1
data: 2026-11-11
validade: 2027-11-11
---

# Curva ABC: classificação de SKUs por importância no faturamento

A Curva ABC ordena os SKUs pela participação no faturamento (ou na margem de contribuição) e os separa em três classes. Serve para decidir onde concentrar atenção, capital e estoque de segurança.

**Critérios de corte (padrão de mercado, princípio de Pareto):**

| Classe | Faturamento acumulado | Perfil típico |
|---|---|---|
| A | até 80% | ~20% dos SKUs; não podem faltar |
| B | de 80% a 95% | ~30% dos SKUs; atenção moderada |
| C | de 95% a 100% | ~50% dos SKUs; baixo impacto individual |

**Fórmulas:**

- `Participação do SKU (%) = Faturamento do SKU ÷ Faturamento total × 100`
- `Participação acumulada (%) = soma das participações do 1º SKU até o SKU atual, com os SKUs ordenados do maior para o menor faturamento`

**Passo a passo:**

1. Somar o faturamento de cada SKU no período (padrão: últimos 90 dias).
2. Ordenar do maior para o menor.
3. Calcular a participação e a participação acumulada.
4. Classificar pelo acumulado.

**Exemplo numérico (loja com faturamento de R$ 100.000 em 90 dias):**

| SKU | Faturamento (R$) | Participação | Acumulado | Classe |
|---|---|---|---|---|
| SKU-01 | 32.000 | 32,0% | 32,0% | A |
| SKU-02 | 24.000 | 24,0% | 56,0% | A |
| SKU-03 | 15.000 | 15,0% | 71,0% | A |
| SKU-04 | 9.000 | 9,0% | 80,0% | A |
| SKU-05 | 6.000 | 6,0% | 86,0% | B |
| SKU-06 | 5.000 | 5,0% | 91,0% | B |
| SKU-07 | 4.000 | 4,0% | 95,0% | B |
| SKU-08 | 2.500 | 2,5% | 97,5% | C |
| SKU-09 | 1.500 | 1,5% | 99,0% | C |
| SKU-10 | 1.000 | 1,0% | 100,0% | C |

Resultado: 4 SKUs (40% do mix) geram 80% do faturamento e são classe A.

**Variação por margem:** a mesma lógica pode usar a margem de contribuição em R$ no lugar do faturamento. Em marketplace isso é recomendado, porque um SKU com alto faturamento e margem baixa (comissão e frete altos) pode gerar pouco lucro.

---
