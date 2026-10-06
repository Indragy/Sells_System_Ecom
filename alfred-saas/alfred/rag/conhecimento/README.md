# Conhecimento preparado para a Fase 4 (RAG)

Corpus extraído da aba "Guia" da Planilha_Compras_Profissional.xlsx —
texto corrido, não dado calculável. **Ainda não foi ingerido em nenhum
índice vetorial**: essa infraestrutura (PostgreSQL + pgvector, chunking,
embeddings) é a própria Fase 4, que ainda não começou. Estes arquivos
são o material pronto para quando ela começar.

- `glossario_compras.md` — termos do setor (SKU, VMD, lead time, ponto
  de pedido, curva ABC, giro, EOQ, MOQ...).
- `formulas_e_metodos.md` — como as contas se encadeiam, os métodos de
  estoque de segurança (incluindo um ainda não implementado: estatístico
  completo, com variância do lead time) e as fontes externas citadas.
- `boas_praticas.md` — heurísticas de processo (somar todos os canais,
  revisar lead time real, não usar trimestre com ruptura como base,
  ajuste de sazonalidade, priorização por curva ABC, avaliação de
  fornecedor).
- `precificacao_reversa.md` — especificação completa de uma
  funcionalidade que o motor ainda não tem (margem → preço), guardada
  como conhecimento de domínio e como spec pronta para a fase futura.

Ver `../ANALISE_PLANILHA.md` para a classificação completa das 12 abas
da planilha (o que é RAG, o que já é dado estruturado, o que já é
motor, o que ficou fora de escopo).
