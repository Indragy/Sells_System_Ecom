---
id: importacao-custo-desembarcado
tema: importacao
marketplace: geral
fonte: texto próprio do Alfred; regras de cálculo em src/nucleo_financeiro.py (custo desembarcado) e src/nucleo_financeiro.py (custo_importacao) (calculadora de custo de importação)
licenca: proprietária (Alfred)
versao: 1
data: 2026-12-09
validade: 2027-06-09
---

# Custo desembarcado: quanto o produto importado custa de verdade

## O que entra no custo

O custo desembarcado (landed cost) é a soma do que se paga até o produto estar no
seu estoque, pronto para vender, dividido pelas unidades:

- preço do fornecedor convertido em reais pelo câmbio do pagamento;
- frete e seguro internacionais;
- tributos da importação (II, IPI, PIS/Cofins-Importação, ICMS, taxa
  Siscomex, AFRMM) que não forem recuperados como crédito;
- despachante aduaneiro, armazenagem no porto/aeroporto, capatazia,
  taxas do agente de cargas (THC, liberação de BL), frete até o depósito;
- custos de câmbio (spread do banco e IOF, se houver) e da trading, se usar.

## Por que o preço da fábrica engana

O preço FOB costuma ser uma fração do custo final. Impostos calculados em
cascata (o ICMS incide sobre os outros tributos) e despesas fixas por
embarque pesam mais em pedidos pequenos. Um embarque pequeno pode ter custo por
unidade bem maior que um contêiner cheio, só pelas despesas fixas.

## Como o Alfred calcula

O Alfred tem uma calculadora de custo de importação feita em Python. Você
informa o preço FOB, a quantidade, o câmbio, o frete, o seguro, as alíquotas
(que vêm do simulador da Receita, do despachante ou do contador) e as
despesas locais; ele devolve o valor aduaneiro, cada tributo, o custo total e
o custo por unidade, e mostra quanto cada parte pesa. A IA só explica o
resultado: ela não inventa alíquota nem faz a conta de cabeça.

## Comprar no Brasil ou importar

Compare o custo desembarcado por unidade com o preço do fornecedor nacional
somando, dos dois lados, o custo de capital parado: a importação exige pagar
semanas ou meses antes de vender (veja prazo e capital de giro). Uma margem
maior na importação pode não compensar se o dinheiro fica parado 4 meses ou
se a quantidade mínima do fornecedor gera excesso de estoque.
