# Alfred vs. gabarito — loja SIMULADA

> ⚠️ **DADOS SIMULADOS.** Nenhum número aqui vem de loja real. A loja, as vendas, os
> fornecedores e a "demanda real" foram gerados por `gerar_loja.py` com semente fixa (2026).
> O resultado mostra como o Alfred se comporta **neste cenário sintético**. Não é prova de
> resultado em cliente.

Reproduzir (≈10 s):

```bash
python simulacao/gerar_loja.py
```

```bash
python simulacao/comparar.py
```

```bash
python simulacao/comparar.py --pior-prazo
```

## 1. O cenário

| Item | Valor |
|---|---|
| SKUs | 150, de 4 categorias (Eletrônicos, Casa, Moda, Beleza) |
| Canais | Mercado Livre 55%, Shopee 30%, Site próprio 15% |
| Histórico enviado ao Alfred | 01/12/2025 a 30/11/2026: 89.135 linhas de pedido |
| Data da análise | 01/12/2026 |
| Gabarito (fora das planilhas) | demanda real diária, incluindo a venda perdida e os 60 dias seguintes (Natal incluído) |
| Fornecedores | 4. Alfa: 12 dias. Gama: 7 dias. Beta: 25 dias, até 45. Delta: 30 dias, até 50. Todos com MOQ e caixa fechada |
| Demanda | Tendência, semana, mês por categoria, Black Friday ×3, Natal ×1,8, Dia das Mães ×1,7 (Moda e Beleza), ruído binomial negativo |

Casos difíceis:

- 22 SKUs intermitentes (15%);
- 10 SKUs novos (10 a 28 dias de vida);
- 20 SKUs com ruptura no histórico (venda observada 0, demanda real > 0);
- 5 SKUs zerados hoje;
- 3 promoções (×3 por 7 dias, depois ×0,6 por 14 dias);
- 8 SKUs com 15–25% de devolução.

Sujeira nas planilhas:

- separador `;`;
- colunas com nomes variados ("Data da Venda", "Cód. Produto", "Qtde", "Situação Pedido"…);
- datas em 3 formatos;
- preço com "R$ 1.234,56" e com vírgula;
- linhas em branco;
- 179 pedidos exportados duas vezes;
- 9 SKUs duplicados no estoque;
- pedidos cancelados e devolvidos.

## 2. A planilha suja entrou?

**Sim, inteira.** O Alfred:

- reconheceu as 17 colunas com nomes diferentes e avisou cada uma;
- leu os 3 formatos de data e o "R$ 1.234,56";
- descartou os 179 pedidos duplicados e os 9 SKUs repetidos no estoque, e avisou;
- tirou 4.708 pedidos cancelados ou devolvidos;
- ignorou as linhas em branco.

Nenhuma linha válida se perdeu. A análise dos 150 SKUs levou ~3 s.

## 3. Resultado: decisão única em 01/12, 60 dias de demanda real

Como foi a comparação:

- **Previsão.** Comparamos a previsão dos próximos 30 dias com a demanda real.
  - WAPE = Σ|previsto − real| / Σ real.
  - Viés = Σ(previsto − real) / Σ real. Um viés negativo quer dizer que a previsão ficou abaixo do real.
- **Estoque.** Simulamos dia a dia, com o mesmo estoque inicial e o mesmo fornecedor.
  - O pedido chega no prazo **real**.
  - O estoque em trânsito chega no dia 5.
- **Média móvel (MM28).** É a média das vendas válidas dos últimos 28 dias.
  - Usa a mesma regra de compra do Alfred, mas **sem estoque de segurança**.

| Grupo | SKUs | WAPE Alfred | WAPE MM28 | Viés Alfred | Viés MM28 | Venda perdida Alfred (un / margem R$) | Venda perdida MM28 (un / margem R$) | Compra Alfred R$ | Compra MM28 R$ | Parado no dia 60, Alfred R$ | Parado no dia 60, MM28 R$ |
|---|---|---|---|---|---|---|---|---|---|---|---|
| **TOTAL** | 150 | **29,5%** | **23,9%** | −21,7% | −20,1% | 14.421 / 1,67 mi | 18.908 / 2,13 mi | **1,76 mi** | **0,42 mi** | **1,41 mi** | **0,45 mi** |
| Regular | 82 | 24,8% | 17,2% | −24,7% | −15,3% | 6.368 / 570 mil | 8.468 / 700 mil | 358 mil | 126 mil | 341 mil | 239 mil |
| Intermitente | 22 | **60,6%** | 95,0% | +7,4% | +31,1% | 246 / 28 mil | 367 / 40 mil | 38 mil | 9 mil | 68 mil | 52 mil |
| Novo (<30 dias) | 10 | 37,9% | 19,0% | +28,4% | −8,3% | 1.374 / 146 mil | 2.556 / 308 mil | **979 mil** | 74 mil | **878 mil** | 85 mil |
| Ruptura no histórico | 20 | 29,5% | 22,8% | −29,5% | −20,3% | 1.298 / 106 mil | 1.672 / 151 mil | 103 mil | 15 mil | 75 mil | 28 mil |
| Ruptura hoje (estoque 0) | 5 | **41,2%** | 62,1% | −41,2% | −62,1% | 3.910 / 661 mil | 4.500 / 760 mil | 261 mil | 191 mil | 0 | 0 |
| Promoção pico+queda | 3 | 27,8% | 17,8% | −27,8% | −17,8% | 66 / 8 mil | 66 / 8 mil | 0 | 0 | 21 mil | 21 mil |
| Devolução alta | 8 | 38,6% | 31,5% | −38,6% | −31,5% | 1.159 / 147 mil | 1.279 / 167 mil | 23 mil | 8 mil | 23 mil | 23 mil |
| Fornecedor com prazo variável | 62 | 30,2% | 23,2% | −21,5% | −18,5% | 5.547 / 557 mil | 7.687 / 781 mil | 1,39 mi | 0,28 mi | 1,08 mi | 0,17 mi |

Os grupos se sobrepõem: um SKU pode estar em mais de um. O prazo real sorteado foi de 28 dias para a Beta e 30 para a Delta.

**Teste de estresse: os fornecedores variáveis entregam no prazo máximo** (45 e 50 dias), com `--pior-prazo`.

| | Alfred | MM28 |
|---|---|---|
| Venda perdida | 16.751 un / R$ 1,90 mi | 19.729 un / R$ 2,21 mi |
| Parado no dia 60 | R$ 1,63 mi | R$ 0,53 mi |

## 4. O que isso diz (leitura de compras)

1. **A previsão do Alfred erra mais que uma média móvel simples.**
   - O WAPE total foi 29,5% contra 23,9%.
   - Nos SKUs regulares foi 24,8% contra 17,2%.
   - Isso repete o backtest anterior (`avaliacao_comercial/`): a média aparada com tendência não ganha da MM28 quando a venda é estável.
2. **As duas previsões ficaram ~20% abaixo do real em dezembro.** O Natal fica de fora pelas mesmas razões do backtest:
   - o fator de evento só entra quando a data da análise já está dentro da janela do evento (13 a 24/12);
   - a janela de 180 dias nunca aplica sazonalidade anual.

   Quem decide compra em 01/12 compra pouco para o Natal.
3. **Onde o Alfred ganha de verdade:**
   - **Intermitente** (Croston): WAPE 61% contra 95%, e um viés quase nulo.
   - **Ruptura hoje**: ele corrige parte da venda zerada. O viés foi −41% contra −62%.
4. **Ele perde 24% menos venda** (14,4 mil contra 18,9 mil unidades, R$ 467 mil a mais de margem preservada). O motivo é o estoque de segurança, não a previsão. Para isso:
   - compra 4,2× mais (R$ 1,76 mi contra R$ 0,42 mi);
   - termina com 3,1× mais capital parado (R$ 1,41 mi contra R$ 0,45 mi).

   Cada R$ 1 de margem salva custou ~R$ 2 a mais de estoque no dia 60.
5. **Bug de dinheiro: SKU novo com prazo longo.**
   - Sem histórico, o estoque de segurança cai no método "pico de demanda" e explode com o prazo.
   - Exemplo: o LJ0123 vende ~17 un/dia, tem estoque de segurança de 2.304 un (≈130 dias) e uma compra sugerida de R$ 263 mil.
   - Os 10 SKUs novos concentram **R$ 878 mil dos R$ 1,41 mi parados** (62%).
   - Correção sugerida, fora deste escopo: limitar o estoque de segurança de SKU novo a N dias de venda, ou pedir confirmação humana quando ele passar de X dias.
6. **Promoção:**
   - Nenhum dos dois métodos comprou; havia estoque.
   - As duas previsões ficaram ~20–28% abaixo: a queda pós-promo terminou antes da análise, e o Natal pesa mais.
   - O caso pico+queda não foi bem testado aqui, porque as 3 promoções caíram longe da data da análise.
7. **Devolução:**
   - O Alfred exclui as vendas devolvidas da velocidade.
   - Contra a demanda **líquida** (o que não volta), o viés foi −23,9%; a MM28 ficou em −15,1%.
   - Contra a demanda bruta, foi −38,6%.
   - Isso só está certo se o item devolvido volta vendável ao estoque. O Alfred não pergunta isso.
8. **Prazo variável:** com o prazo máximo, o Alfred perde 2.330 unidades a mais e a MM28, 821 a mais. Mesmo assim, o Alfred continua perdendo menos no total.

## 5. Veredito (sobre dados simulados)

| Pergunta | Resposta |
|---|---|
| Aguenta planilha suja de lojista? | **Sim.** Foi o melhor resultado do teste. |
| Prevê melhor que uma média móvel? | **Não**, exceto em intermitentes e SKUs zerados hoje. |
| Evita ruptura? | **Em parte.** Perde 24% menos venda, mas ainda erra o Natal (−21% de viés). |
| Evita estoque parado? | **Não.** Deixa 3× mais capital parado, 62% dele em SKUs novos. |
| Pode ir para cliente decidir compra sozinho? | **Não**, sem antes: (a) limitar o estoque de segurança de SKU novo; (b) aplicar o evento futuro (Natal) na previsão feita antes da janela; (c) usar sazonalidade anual quando houver 12 meses. |

## 6. Limites deste teste

- É **uma decisão única** com 60 dias, não uma revisão contínua. Na vida real o lojista
  repediria no meio do caminho, o que reduz a ruptura dos dois métodos.
- A MM28 não tem estoque de segurança. Por isso ela perde mais venda por construção, e a
  comparação justa de ruptura fica entre "Alfred" e "MM28 + algum estoque de segurança",
  que não foi rodada.
- O prazo real é **um sorteio** por fornecedor (o estresse cobre o pior caso).
- O "em trânsito" chega no dia 5 por premissa; a planilha não traz data.
- Uma única semente. Outras sementes mudam os números; a direção dos achados 1, 3, 4 e 5
  deve se manter, mas isso não foi verificado.
- Gerador e gabarito foram escritos pela mesma pessoa que conhece o Alfred: há risco de o
  cenário favorecer ou punir comportamentos conhecidos.

Arquivos (em `simulacao/dados/`, fora do git, recriados pela semente):

- `entrada/`: as 3 planilhas sujas;
- `gabarito/`: demanda real, prazo real e perfil de cada SKU;
- `resultado*.json` e `resultado_por_sku*.csv`.
