# Alfred vs. gabarito — loja SIMULADA

> ⚠️ **DADOS SIMULADOS.** Nenhum número aqui vem de loja real. A loja, as vendas, os
> fornecedores e a "demanda real" foram gerados por `gerar_loja.py` com semente fixa (2026).
> O resultado mostra como o Alfred se comporta **neste cenário sintético**. Não é prova de
> resultado em cliente.

Reproduzir (≈1 min no total):

```bash
python simulacao/gerar_loja.py
```

```bash
python simulacao/comparar.py
```

```bash
python simulacao/comparar.py --pior-prazo
```

```bash
python simulacao/backtest_origens.py
```

## 0. Correção da primeira versão deste relatório (07/12)

A primeira versão media o erro da previsão com a coluna `previsao_demanda_diaria`.
Essa coluna é a previsão **crua**. A taxa que o Alfred usa de fato na compra é
`velocidade_referencia`, já com piso e teto. Com a taxa certa, o retrato mudou:

- **Antes (errado):** "o Alfred prevê cerca de 21% abaixo do real em dezembro".
- **Certo:** o Alfred comprava **12% acima** do real, com erro de 32,7% contra 23,9% da média móvel.

A simulação de estoque (venda perdida e capital parado) já usava a quantidade sugerida
de verdade e estava certa. Ela também não passava o calendário comercial, que a API passa.
Agora passa.

## 1. O cenário

| Item | Valor |
|---|---|
| SKUs | 150, de 4 categorias |
| Canais | Mercado Livre 55%, Shopee 30%, Site próprio 15% |
| Histórico enviado | 01/12/2025 a 30/11/2026: 89.135 linhas de pedido |
| Data da análise | 01/12/2026, e mais 6 datas no backtest |
| Gabarito (fora das planilhas) | demanda real diária, incluindo a venda perdida e os 60 dias seguintes |
| Fornecedores | Alfa: 12 dias. Gama: 7 dias. Beta: 25 dias, até 45. Delta: 30 dias, até 50. Todos com pedido mínimo e caixa fechada |
| Demanda | Tendência, semana, mês por categoria, Black Friday ×3, Natal ×1,8, Dia das Mães ×1,7, ruído |

Casos difíceis:

- 22 SKUs intermitentes;
- 10 SKUs novos;
- 20 SKUs com ruptura no histórico;
- 5 SKUs zerados hoje;
- 3 promoções com pico e queda;
- 8 SKUs com devolução alta.

Sujeira nas planilhas:

- separador `;` e colunas com nomes variados;
- datas em 3 formatos;
- preço com "R$ 1.234,56";
- linhas em branco;
- 179 pedidos duplicados;
- SKU repetido no estoque;
- pedidos cancelados e devolvidos.

**A planilha suja entrou inteira.** As 17 colunas foram reconhecidas. Os duplicados, os
cancelados e os devolvidos saíram, com aviso de cada um. A análise leva ~3 s.

## 2. O que estava errado e foi corrigido no Alfred (09/12)

| # | Defeito encontrado na simulação | Correção |
|---|---|---|
| 1 | A Black Friday dos últimos 7 dias virava "alta sustentada" em 100 dos 150 SKUs e inflava a taxa de compra | O piso (média de 7/14/30 dias) ignora os dias de evento do calendário |
| 2 | O piso da média recente atropelava o Croston nos intermitentes: erro de 126% | Croston sem piso e sem evento herdado da categoria |
| 3 | Um evento só entrava se a data da análise já estivesse dentro dele: quem compra em 01/12 comprava sem o Natal | O evento entra pela fração do horizonte da compra que ele ocupa, depois do piso e do teto |
| 4 | O estoque de segurança de SKU novo com prazo longo chegava a 130 dias de venda | Teto de 1,65 × demanda × √(prazo máximo) |

Arquivos: `src/analysis.py`, `src/forecast.py` e o teste novo em `tests/test_analysis.py`.
Os 734 testes passam.

## 3. Resultado em 01/12: decisão única, 60 dias de demanda real

Como foi a comparação:

- **Erro:** a taxa de compra × 30 contra a demanda real dos 30 dias seguintes.
  - WAPE = Σ|previsto − real| / Σ real.
  - Viés negativo quer dizer previsão abaixo do real.
- **Estoque:** simulação dia a dia, com o mesmo estoque inicial e o mesmo fornecedor.
  - O pedido chega no prazo **real**.
  - O estoque em trânsito chega no dia 5.
- **MM28:** média das vendas válidas dos últimos 28 dias, com a mesma regra de compra, **sem
  estoque de segurança**.

| Total (150 SKUs) | Alfred antes | **Alfred depois** | MM28 |
|---|---|---|---|
| Erro (WAPE) | 32,7% | **17,0%** | 23,9% |
| Viés | +12,0% | **−1,4%** | −20,1% |
| Venda perdida (un) | 14.421 | **13.834** | 18.873 |
| Margem perdida | R$ 1,67 mi | **R$ 1,51 mi** | R$ 2,13 mi |
| Compra no dia 1 | R$ 1,76 mi | **R$ 1,03 mi** | R$ 0,44 mi |
| Estoque parado no dia 60 | R$ 1,41 mi | **R$ 0,57 mi** | R$ 0,46 mi |

Alfred depois das correções, por grupo (os grupos se sobrepõem):

| Grupo | SKUs | WAPE Alfred | WAPE MM28 | Viés Alfred | Viés MM28 | Venda perdida Alfred / MM28 (un) | Parado no dia 60, Alfred / MM28 |
|---|---|---|---|---|---|---|---|
| Regular | 82 | **13,1%** | 17,2% | +4,1% | −15,3% | 6.713 / 8.468 | R$ 319 mil / R$ 239 mil |
| Intermitente | 22 | **68,2%** | 95,0% | −19,0% | +31,1% | 265 / 338 | R$ 67 mil / R$ 66 mil |
| Novo (<30 dias) | 10 | 29,4% | **19,0%** | −3,4% | −8,3% | 1.520 / 2.550 | R$ 90 mil / R$ 85 mil |
| Ruptura no histórico | 20 | **11,4%** | 22,8% | +0,1% | −20,3% | 1.165 / 1.672 | R$ 33 mil / R$ 28 mil |
| Ruptura hoje (estoque 0) | 5 | **28,2%** | 62,1% | −28,2% | −62,1% | 2.922 / 4.500 | R$ 19 mil / 0 |
| Promoção pico+queda | 3 | **9,3%** | 17,8% | +4,4% | −17,8% | 66 / 66 | R$ 21 mil / R$ 21 mil |
| Devolução alta | 8 | **23,0%** | 31,5% | −13,9% | −31,5% | 1.183 / 1.279 | R$ 23 mil / R$ 23 mil |
| Fornecedor com prazo variável | 64 | **14,8%** | 23,5% | −4,8% | −18,7% | 5.525 / 7.657 | R$ 279 mil / R$ 185 mil |

**Teste de estresse: os fornecedores variáveis entregam no prazo máximo** (45 e 50 dias).

| | Alfred | MM28 |
|---|---|---|
| Venda perdida | 16.116 un / R$ 1,74 mi | 19.699 un / R$ 2,21 mi |
| Parado no dia 60 | R$ 0,80 mi | R$ 0,55 mi |

## 4. Backtest em 7 datas de análise (`backtest_origens.py`)

| Data da análise | WAPE Alfred antes | **WAPE Alfred depois** | WAPE MM28 | Viés Alfred depois | Viés MM28 |
|---|---|---|---|---|---|
| 01/03 | 18,9% | **18,3%** | 20,2% | −4,9% | −16,5% |
| 20/04 (Dia das Mães no horizonte) | 24,6% | **24,7%** | 27,4% | −11,6% | −22,8% |
| 01/07 | 16,6% | **16,7%** | 17,6% | −1,4% | −3,5% |
| 01/09 | 18,6% | 18,0% | **15,1%** | +1,8% | −7,5% |
| 01/11 (Black Friday no horizonte) | 36,2% | **35,9%** | 41,0% | −35,3% | −40,2% |
| 15/11 | 38,8% | **36,2%** | 41,4% | −35,8% | −40,6% |
| 01/12 (Natal no horizonte) | 32,7% | **17,0%** | 23,9% | −1,4% | −20,1% |
| **Média** | 26,6% | **23,8%** | 26,7% | | |

## 5. Leitura de compras

1. **A taxa de compra do Alfred agora ganha da média móvel em 6 de 7 datas** (erro médio de 23,8%
   contra 26,7%). Perde só em 01/09, por 3 pontos.
2. **O Natal entra quando a data da análise é 01/12**: viés de −1% contra −20%. O efeito vem do
   Natal de 2025, que está no histórico.
3. **A Black Friday (01/11) e o Dia das Mães (20/04) ainda ficam de fora**: viés de −35% e −12%.
   O histórico simulado começa em 12/2025 e não tem a ocorrência anterior desses eventos. O
   Alfred não inventa o efeito e avisa que não há histórico. **Com 2 anos de vendas, isso
   funciona.** Com 12 meses ou menos, o lojista precisa informar o reforço à mão.
4. **Ele perde 27% menos venda que a MM28** (R$ 620 mil a mais de margem preservada) e deixa
   R$ 110 mil a mais parado no dia 60. Cada R$ 1 a mais de estoque parado preservou ~R$ 5,6 de
   margem. Antes das correções, essa troca era de R$ 1 para R$ 0,5.
5. **SKU novo:** o estoque parado desses SKUs caiu de R$ 878 mil para R$ 90 mil. O erro (29%)
   ainda é pior que o da MM28 (19%): com menos de 30 dias, a previsão robusta tem pouco dado.
6. **Devolução:** contra a demanda líquida (o que não volta), o viés foi +6,7%; a MM28 ficou em
   −15,1%. Isso só está certo se o item devolvido volta vendável ao estoque. O Alfred não
   pergunta isso.

## 6. O que ainda falta

| Item | Situação |
|---|---|
| Sazonalidade anual (mês a mês) | **Não feito.** Com 12 meses não há como separar sazonalidade de tendência. Com 24 meses, o efeito dos eventos já entra pelo calendário |
| Escolher o método por SKU pelo menor erro recente | **Não feito.** Depois das correções, o Alfred já ganha da MM28 na média; fica para quando houver dado real |
| Tendência só quando for estatisticamente significativa | **Não feito.** O piso e o teto já limitam o efeito |
| Reforço manual de evento quando não há histórico | **Não feito.** É a próxima correção de maior valor (Black Friday em loja com menos de 1 ano) |

## 7. Limites deste teste

- Uma única semente e uma loja simulada. Outras sementes mudam os números; a direção não foi
  verificada.
- A decisão de compra é única, sem recompra no meio do caminho.
- A MM28 não tem estoque de segurança, então perde mais venda por construção.
- O prazo real é um sorteio por fornecedor; o estresse cobre o pior caso.
- No backtest de várias datas, o estoque informado é o de 01/12 (afeta só a censura de ruptura).
- O gerador e o gabarito foram escritos por quem conhece o Alfred: há risco de o cenário
  favorecer ou punir comportamentos conhecidos.
- `avaliacao_comercial/backtest_previsao.py` mede a previsão crua, sem piso, teto nem evento do
  horizonte, e não foi refeito.

Arquivos (em `simulacao/dados/`, fora do git, recriados pela semente):

- `entrada/`: as 3 planilhas sujas;
- `gabarito/`: demanda real, prazo real e perfil de cada SKU;
- `resultado*.json` e `resultado_por_sku*.csv`.
