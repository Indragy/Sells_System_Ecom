# Análise completa — o que puxar da Planilha_Compras_Profissional.xlsx

Classificação das 12 abas, uma por uma. Conclusão principal, direta:
**a maior parte da planilha NÃO é conteúdo de RAG** — é dado calculável
(estruturado) ou lógica de cálculo (motor). RAG é a exceção aqui, não a
regra, porque isso é justamente o princípio do Alfred: número nunca vem
de texto "lembrado" por um modelo, vem de conta determinística. Forçar
dado calculável para dentro de um índice vetorial seria piorar a
precisão, não melhorar.

| # | Aba | O que é | Onde foi parar |
| --- | --- | --- | --- |
| 1 | Guia | Texto corrido: passo a passo, glossário, fórmulas explicadas, boas práticas, fontes | **RAG** — `alfred/rag/conhecimento/` (4 arquivos, prontos para a Fase 4) |
| 2 | Compras | Fórmulas de reposição (ES, PP, qtd. sugerida) em Excel | **Motor** — reimplementado e testado em `alfred/engine/formulas.py` (não copiado, comparado fórmula a fórmula; 1 lacuna real corrigida: MOQ) |
| 3 | Pedido de Compra | Documento por fornecedor pronto para enviar | **Motor** — `alfred/engine/pedido_compra.py` |
| 4 | Cotações | Comparação de propostas por custo pousado | **Motor** — `alfred/engine/cotacoes.py` |
| 5 | Precificação | Fórmula de preço reverso (margem → preço) | **RAG + spec futura** — fórmula documentada em `conhecimento/precificacao_reversa.md`; motor NÃO implementado (fora de escopo das Fases 1-5, candidato a fase futura) |
| 6 | Simulador | Mesma fórmula da Precificação, em lote, para todos os produtos × canais | **Fora de escopo** — mesmo motivo da Precificação, mencionado na spec acima |
| 7 | Painel | Dashboard agregado (somas, por fornecedor, por curva) | **Nada a extrair** — é visualização, não dado nem fórmula nova; equivalente ao dashboard que o Alfred já tem |
| 8 | Custos Operacionais | Despesas fixas mensais (aluguel, folha...) | **Motor** — `alfred/engine/custos_operacionais.py` |
| 9 | Canais e Taxas | Tabela de comissão/taxa fixa por faixa de preço (ML/Shopee/site) | **Dado estruturado** — `alfred/reference_data/canais_e_taxas.json` (consumido por `alfred/engine/taxas_canal.py`) |
| 10 | Fornecedores | Cadastro (lead time médio E máximo, MOQ, avaliação de entrega/qualidade) | **Dado estruturado, ainda não modelado** — `lead_time_maximo` já é usado pela calculadora como parâmetro solto; um `Fornecedor` canônico de verdade (com histórico de avaliação) é trabalho da Fase 1, ainda não feito |
| 11 | Parâmetros | Config do planejamento (peso de trimestre, ciclo, curva ABC, EOQ) | **Dado estruturado** — `alfred/reference_data/parametros_exemplo.json` |
| 12 | Calc (163 colunas, oculta) | Memória de cálculo das fórmulas de Precificação/Simulador em Excel | **Nada a extrair** — plumbing interno do Excel, não dado nem fórmula nova além do que a aba 5 já expõe em prosa |

## O que isso significa na prática

- **RAG real, hoje**: só a aba Guia. 4 documentos em
  `alfred/rag/conhecimento/`, preparados, não ingeridos ainda (não há
  pgvector de pé).
- **Dado estruturado, já em uso**: taxas de canal e parâmetros de
  exemplo (extraídos antes desta rodada).
- **Motor novo, construído e testado nesta rodada**: fórmulas de
  reposição com MOQ corrigido, despesas fixas na saúde financeira,
  cotação por custo pousado, pedido de compra, calculadora "e se?"
  (CLI + API).
- **Fora de escopo, documentado para depois**: precificação reversa e
  simulador (problema diferente — precificação/margem, não reposição).
