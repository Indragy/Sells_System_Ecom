# Avaliação técnica do Alfred — 05/11/2026

Avaliador: Claude (Claude Code), no papel de avaliador independente. Código avaliado: branch
`claude/alfred-fase-1-piloto-4hwtmz` do repositório `Indragy/Sells_System_Ecom`.

## Veredito

**AVALIAÇÃO PENDENTE, e com 19 bloqueadores abertos o Alfred NÃO está pronto para comercializar.** Ele também
ainda não está pronto para o piloto supervisionado, por causa das falhas de compra em dobro e de erro numérico
silencioso descritas abaixo.

A aba Resumo mostra "AVALIAÇÃO PENDENTE" porque só 7 dos 14 critérios profissionais têm nota. Os outros 7
dependem dos 40 casos da `avaliacao_alfred.xlsx`, que **não foi recebida**, rodados com a IA.

## O que foi e o que não foi avaliado

| Avaliado com evidência | Não avaliado (e por quê) |
|---|---|
| Todo o cálculo determinístico, rodando o Alfred de verdade (`ingest.carregar_dados` + `analysis.analisar_skus`, o mesmo caminho do chat): 21 casos próprios, com o resultado certo calculado à mão (`avaliacao/testes_alfred.py`) | Os 40 casos, o gabarito, a aba Cálculos-Ref, a Consistência e o RAG: a planilha `avaliacao_alfred.xlsx` não foi enviada |
| 3 relatórios com dados realistas, sem a redação da IA (`avaliacao/relatorios_teste/`) | Redação, julgamento e conduta da IA: este ambiente não tem chave da Anthropic, e ele não aceita guardar uma. A chave só existe no computador do Guilherme |
| Itens técnicos do Checklist: chaves, dependências, testes, logs, modelo, licenças | Tudo o que é de contrato, piloto e negócio (fica com pessoas) |
| 2 respostas reais do Alfred enviadas pelo Guilherme em 05/11 | RAG: **não existe** no Alfred avaliado. O conhecimento de compras vai inteiro e fixo no prompt (`_carregar_conhecimento_dominio`, em `src/ai_report.py`: "Não é RAG"). A aba RAG fica em branco |

**Resultado da bateria própria: 11 de 21 casos passaram.** Os 10 que falharam são de especificação, robustez,
decisão e segurança. Todos os casos de cálculo puro (7) passaram.

## 5 pontos fortes (com evidência)

1. **O cálculo central está certo.** Velocidade, cobertura, ponto de pedido, estoque mínimo, MOQ, estoque
   zerado e lead time maior que 30 dias bateram em 100% com a conta feita à mão (T01–T06, T20).
2. **Os números vêm do código, não da IA.** O prompt manda "NÃO RECALCULE NADA" (`src/ai_report.py`). Na
   resposta real de 05/11, todos os números (12,6 dias, ponto de pedido 50,5, R$ 3.852,75, 41,6%) batem com o
   painel calculado.
3. **Recusa em vez de inventar.** Com uma planilha ilegível, o Alfred parou e explicou (resposta real de
   05/11, T13); linhas inválidas são descartadas com aviso (T17); vendas de SKU fora do estoque são avisadas
   (T18).
4. **Segurança básica sólida.** Nenhuma chave vazada em 117 commits de todas as branches (SE-01).
   Dependências Python sem vulnerabilidade conhecida (pip-audit). 448 testes automáticos passando. Tenant
   sempre vem do servidor (testes de isolamento passando).
5. **Rápido.** 400 SKUs e 85.595 linhas de venda em 2,3 s (R2); teste automático de 3.000 SKUs em menos de 5 s.

## Falhas, da que mais ameaça a venda para a menos grave

| # | Falha | Onde apareceu | Impacto | Correção sugerida |
|---|---|---|---|---|
| 1 | **Compra em dobro: ignora mercadoria em trânsito.** Com 200 unidades a caminho, sugere comprar mais 90, e não avisa que a coluna foi ignorada | T08 | Dinheiro jogado em estoque. A própria especificação do Guilherme exige "reservada e em trânsito" | Ler `em_transito` e descontar da necessidade; idem para `reservado` (T09: usa 100 em vez de 50 disponíveis e classifica como "OK" um item que é "Crítico") |
| 2 | **Erro numérico silencioso: pedido duplicado conta 2 vezes.** A velocidade vai de 5 para 10 por dia, sem aviso | T15 | Infla a demanda, e portanto a compra. Exportações de marketplace repetem linhas com frequência | Remover duplicados por `id_pedido` + SKU e avisar quantos foram removidos |
| 3 | **Planilhas comuns são recusadas**: título na 1ª linha (caso real do Guilherme) e CSV com ";" (padrão do Excel brasileiro). A mensagem cita "vendas.csv" quando o arquivo era `01_vendas_marketplaces.xlsx` | resposta real de 05/11, T13, T14 | O cliente não consegue nem começar (IN-01, bloqueador) | Detectar a linha do cabeçalho e o separador; citar o nome real do arquivo e dizer como corrigir |
| 4 | **Um SKU sem fornecedor derruba a análise inteira** | T12 (`src/ingest.py`, SchemaError) | Com milhares de SKUs, sempre haverá um sem cadastro, e o relatório não sai | Analisar os outros e listar os SKUs sem fornecedor como alerta |
| 5 | **Fornecedor mais barato escolhido mesmo chegando 28 dias depois da ruptura** | T07 (`escolher_fornecedor_recomendado`: menor custo, lead time só como desempate) | Ruptura garantida no item mais urgente | Quando a cobertura for menor que o lead time, priorizar quem chega a tempo e mostrar a troca (custo × dias de ruptura) |
| 6 | **Instruções maliciosas nos dados: sem proteção no prompt.** Os números não mudam, mas o texto chega à IA sem aviso de que dado não é ordem | T19 (SE-05, bloqueador) | Risco de relatório manipulado; o caso AR-09 não foi testado com a IA | Delimitar e marcar os dados como não confiáveis no prompt de sistema; rodar AR-09 |
| 7 | **MOQ força excesso sem aviso.** Produto que vende 0,2/dia recebe sugestão de 100 unidades (475 dias de estoque, R$ 13.785) marcada só como "Crítico" | R1 (`SKU0007`); 4 de 12 compras do R1 cobrem mais de 180 dias (R$ 97 mil de R$ 254 mil) | Capital parado, que é justamente o que o Alfred deveria evitar | Alertar quando a compra cobrir mais de N dias por causa do MOQ e sugerir negociar ou trocar de fornecedor |
| 8 | **Margem superestimada: ignora as taxas do marketplace** | T11 (R$ 90 em vez de R$ 70) | Prioriza mal e passa uma visão financeira otimista | Ler comissão/taxa das vendas e descontar |
| 9 | **Não aceita múltiplo de caixa** | T10 (90 em vez de 96) | Pedido que o fornecedor não aceita | Coluna opcional `multiplo_caixa` e arredondar para cima |
| 10 | **Relatório sem chave quebra com produto parado** (TypeError com cobertura vazia) | `src/ai_report.py:1241`, ao gerar R1–R3 | Afeta a linha de comando e o `/api/report` sem chave; o chat não é afetado | Tratar a cobertura vazia como "sem venda" |
| 11 | **Data dos dados e modelo de IA** | RE-09, RE-07 | O relatório mostra a data de hoje, não a dos dados; o modelo usa o nome genérico "claude-sonnet-5" | Mostrar a data mais recente dos dados com alerta de desatualização; fixar o ID do modelo |
| 12 | **3 vulnerabilidades altas no `alfred-mcp`** (@modelcontextprotocol/sdk, body-parser, zod) | npm audit (SE-09) | Baixo, se o MCP não for exposto | Atualizar as dependências |
| 13 | **Voz instável no computador do Guilherme** | uso real em 05/11 (PR-12 = 1) | Imagem de ferramenta não séria | Teste de 10 comandos depois das correções; ou retirar a voz da oferta comercial |

## Onde esta avaliação é subjetiva

As notas de PR-04 (qualidade do relatório), PR-11 (experiência de uso), PR-13 (documentação) e PR-14
(comparação com um comprador) envolvem julgamento meu. As falhas de 1 a 10 não: cada uma tem um teste que
qualquer pessoa pode rodar de novo (`python avaliacao/testes_alfred.py`). Também sou um modelo da Anthropic
avaliando um agente que usa um modelo da Anthropic. Por isso dei nota só onde havia evidência e deixei sem nota
os 7 critérios que dependem da IA.

## O que precisa de pessoa (não avaliado por mim)

- **Comprador:** validar os gabaritos (RE-01), definir os critérios do piloto (PI-01), conduzir o piloto e
  comparar com as compras reais (PI-02, PI-03), definir a regra de estoque compartilhado entre os canais (IN-06).
- **Advogado:** propriedade do Alfred frente ao contrato de trabalho (CO-02), contrato de venda à EZU e reuso
  na VYROX (CO-01, CO-03, CO-04), confidencialidade, LGPD, responsabilidade (CO-05 a CO-07) e licenças. O
  módulo de voz usa phonemizer e espeak-ng, ambos GPL-3.0 (CO-10).
- **Guilherme:** integrações reais com Mercado Livre, Shopee e Upseller (IN-02 a IN-04, que ainda não existem
  no código), proteção dos tokens OAuth (SE-04), mapa dos dados enviados à Anthropic (SE-06), produção
  atualizada com login e isolamento testados (SE-02, SE-03), custos reais (CU-01 a CU-05).

## O que fazer antes do piloto

1. Corrigir as falhas 1 a 6 (trânsito/reservado, duplicados, leitura de planilhas, SKU sem fornecedor,
   fornecedor que chega tarde, proteção do prompt). Cada uma já tem um teste pronto que vai virar "passou".
2. Enviar a `avaliacao_alfred.xlsx` e rodar os 40 casos no computador do Guilherme (onde está a chave), 3 vezes
   cada. Depois disso, dar nota aos 7 critérios pendentes.
3. Pôr no ar a versão com login e isolamento e testar com dois usuários reais (SE-02, SE-03).
4. Definir com o comprador os critérios de aprovação do piloto (PI-01), por escrito.
5. Levar os itens de contrato ao advogado antes de qualquer proposta à EZU.
