---
id: sazonalidade-em-e-commerce
tema: compras
marketplace: geral
fonte: texto próprio do Alfred (revisão de data/conhecimento/compras-fornecedores-marketplace.md)
licenca: proprietária (Alfred)
versao: 1
data: 2026-11-11
validade: 2027-11-11
---

# Sazonalidade em e-commerce: como ajustar a previsão de compra

Sazonalidade é a variação previsível de demanda em certas épocas. Em e-commerce brasileiro, as datas comerciais e as campanhas dos marketplaces mudam a demanda de forma forte e repetida.

**Fórmulas:**

`Índice sazonal do mês = Vendas do mês no ano anterior ÷ Média mensal de vendas do ano anterior`

`Previsão do mês = Média mensal base atual × Índice sazonal × (1 + Crescimento esperado)`

`Data limite do pedido = Data do evento − Dias de antecedência do estoque − Tempo de envio ao Full/depósito − Lead time do fornecedor`

**Exemplo numérico (Black Friday):**

- Novembro do ano anterior: 1.800 unidades; média mensal do ano anterior: 1.000 → índice sazonal = **1,8**
- Média mensal atual: 1.100 unidades; crescimento esperado: 10%
- Previsão para novembro = 1.100 × 1,8 × 1,10 = **2.178 unidades**
- Black Friday 2026: 27/11. Estoque precisa estar disponível 10 dias antes (período de aquecimento), o envio ao Full leva 7 dias e o lead time do fornecedor é 20 dias.
- Data limite do pedido = 27/11 − 10 − 7 − 20 = **21/10**

**Calendário comercial do e-commerce brasileiro:**

| Data | Quando | Observação |
|---|---|---|
| Volta às aulas | Janeiro a fevereiro | Papelaria, mochilas, eletrônicos |
| Dia do Consumidor | 15 de março | Campanhas de desconto |
| Páscoa | Março ou abril (data móvel) | Chocolates, presentes |
| Dia das Mães | 2º domingo de maio | 2ª maior data do varejo |
| Dia dos Namorados | 12 de junho | Presentes |
| Dia dos Pais | 2º domingo de agosto | Presentes masculinos |
| Campanhas "dia duplo" | 9/9, 10/10, 11/11, 12/12 | Fortes na Shopee, com picos de 1 dia |
| Dia das Crianças | 12 de outubro | Brinquedos |
| Black Friday | Última sexta de novembro | Maior pico do ano; o mês inteiro aquece |
| Natal | Dezembro (pico até ~15/12 por causa do frete) | Vendas caem após o prazo de entrega |

**Regras de ajuste:**

- Após o pico, a demanda costuma cair abaixo da média por 1 a 3 semanas. Não usar o mês do pico como base para a compra seguinte.
- Fornecedores e transportadoras atrasam mais em outubro, novembro e dezembro. Somar alguns dias de folga ao lead time.
- Devoluções aumentam depois de datas de presente, o que devolve unidades ao estoque (ver seção de devoluções).
- Sem histórico do ano anterior, usar o índice sazonal da categoria ou de SKUs semelhantes e marcar a previsão como de baixa confiança.

---
