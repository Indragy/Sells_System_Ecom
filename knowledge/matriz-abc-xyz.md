---
id: matriz-abc-xyz
tema: estoque
marketplace: geral
fonte: texto próprio do Alfred (revisão de data/conhecimento/gestao-estoque.md)
licenca: proprietária (Alfred)
versao: 1
data: 2026-11-11
validade: 2027-11-11
---

# Matriz ABC/XYZ: política de estoque combinando valor e previsibilidade

A matriz cruza a Curva ABC (importância no faturamento) com a Curva XYZ (previsibilidade da demanda) e gera 9 grupos, cada um com uma política de estoque diferente.

| | **X (estável)** | **Y (oscilante)** | **Z (errático)** |
|---|---|---|---|
| **A (alto valor)** | **AX:** reposição automática e frequente, estoque de segurança baixo, nunca faltar | **AY:** estoque de segurança médio, revisar previsão toda semana | **AZ:** estoque de segurança alto ou compra sob demanda, acompanhamento manual |
| **B (médio valor)** | **BX:** reposição automática, lotes maiores | **BY:** revisão quinzenal | **BZ:** estoque de segurança moderado, evitar lotes grandes |
| **C (baixo valor)** | **CX:** lotes grandes e pouco frequentes (reduz custo de pedido) | **CY:** estoque mínimo | **CZ:** candidato a descontinuar ou comprar só sob encomenda |

**Exemplo de aplicação:**

- SKU-01 é classe A (32% do faturamento) e classe X (CV = 0,08) → **AX**: reposição semanal automática, com meta de ruptura zero.
- SKU-09 é classe C (1,5% do faturamento) e classe Z (CV = 1,16) → **CZ**: não manter estoque de segurança; avaliar se continua no mix.

**Regra prática:** AX e AY recebem prioridade máxima em qualquer sugestão de compra. CZ nunca recebe compra grande sem aprovação humana.

---
