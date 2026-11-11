---
id: estoque-de-seguranca
tema: estoque
marketplace: geral
fonte: texto próprio do Alfred (revisão de data/conhecimento/gestao-estoque.md)
licenca: proprietária (Alfred)
versao: 1
data: 2026-11-11
validade: 2027-11-11
---

# Estoque de segurança (safety stock): proteção contra variação de demanda e atraso

O estoque de segurança é a quantidade extra mantida para absorver picos de venda e atrasos do fornecedor sem ruptura. Existem três fórmulas, da mais simples para a mais precisa.

## Fórmula 1: por dias de cobertura (mais simples)

`ES = Demanda média diária × Dias de segurança`

**Exemplo:** 12 unidades/dia × 3 dias de segurança = **36 unidades**.

## Fórmula 2: pela diferença entre o pior caso e o caso médio

`ES = (Demanda máxima diária × Lead time máximo) − (Demanda média diária × Lead time médio)`

**Exemplo:**

- Demanda máxima diária: 18 unidades; lead time máximo: 14 dias
- Demanda média diária: 12 unidades; lead time médio: 10 dias
- ES = (18 × 14) − (12 × 10) = 252 − 120 = **132 unidades**

Essa fórmula tende a superestimar o ES, porque supõe que o pico de demanda e o maior atraso acontecem ao mesmo tempo.

## Fórmula 3: estatística, por nível de serviço (mais precisa)

Quando só a demanda varia:

`ES = Z × σd × √LT`

Quando a demanda e o lead time variam:

`ES = Z × √( LT × σd² + d² × σLT² )`

- **Z:** fator do nível de serviço desejado (probabilidade de não faltar produto no ciclo)
- **σd:** desvio padrão da demanda diária
- **LT:** lead time médio em dias
- **d:** demanda média diária
- **σLT:** desvio padrão do lead time em dias

| Nível de serviço | Z |
|---|---|
| 80% | 0,84 |
| 90% | 1,28 |
| 95% | 1,65 |
| 97,5% | 1,96 |
| 99% | 2,33 |

**Exemplo (só demanda varia):** Z = 1,65 (95%), σd = 4 un/dia, LT = 10 dias

- ES = 1,65 × 4 × √10 = 1,65 × 4 × 3,162 = 20,87 → **21 unidades**

**Exemplo (demanda e lead time variam):** Z = 1,65, σd = 4, LT = 10, d = 12, σLT = 2 dias

- LT × σd² = 10 × 16 = 160
- d² × σLT² = 144 × 4 = 576
- ES = 1,65 × √(160 + 576) = 1,65 × √736 = 1,65 × 27,13 = 44,76 → **45 unidades**

**Leitura:** a variação do lead time (fornecedor que atrasa) mais que dobrou o estoque de segurança necessário. Fornecedor pouco confiável custa capital parado.

**Nível de serviço recomendado por classe:** A = 95% a 98%; B = 90% a 95%; C = 80% a 90%.

---
