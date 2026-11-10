# Desempenho do Alfred — teste de carga

Teste: `tests/test_carga.py` (roda junto com a suíte e no CI).

## Cenário

| Item | Volume |
|---|---|
| SKUs | 5.000 |
| CNPJs / depósitos | 3 (cada SKU tem estoque nos 3 → 15.000 linhas de estoque) |
| Vendas | 180.000 linhas em 90 dias, 3 canais, 25% canceladas, + 500 pedidos duplicados e 50 linhas inválidas de propósito |
| Fornecedores | 2 por SKU (10.000 linhas) |

Caminho medido: o mesmo do chat — ler as 3 planilhas CSV (`carregar_dados`),
calcular (`analisar_skus`) e montar o relatório (`montar_payload`). A IA não
entra na conta (o tempo dela depende da Anthropic e tem orçamento próprio).

## Tempo máximo

**60 segundos** para o cenário inteiro. O teste falha se passar disso.
O limite pode ser ajustado só para máquinas mais lentas com a variável
`ALFRED_LIMITE_CARGA_SEGUNDOS` (nunca para "fazer passar" no CI).

## Medições

| Data | Máquina | Leitura | Cálculo | Total |
|---|---|---|---|---|
| 10/11/2026 | servidor de nuvem de desenvolvimento (4 núcleos, Python 3.11) — antes da otimização | 4,1 s | 20,4 s | 26,6 s |
| 10/11/2026 | mesma máquina, depois de tirar o pandas da escolha de fornecedor | 4,3 s | 14,8 s | 21,1 s |

## Limitações conhecidas (sem maquiagem)

- **Não medido no computador do dono** (Core 2 Quad, sem AVX). Processador
  dessa geração costuma ser 2 a 4 vezes mais lento; para 5.000 SKUs o tempo
  pode passar de 60 s. Para lojas desse porte, rodar no servidor.
- **Vercel**: a função tem tempo máximo configurado em `vercel.json`
  (`maxDuration`). Com 5.000 SKUs o cálculo cabe; somado à IA, o pedido usa
  o orçamento de tempo descrito em `docs/OPERACAO.md`.
- O tamanho máximo de upload (por arquivo) continua valendo antes de tudo isso.
