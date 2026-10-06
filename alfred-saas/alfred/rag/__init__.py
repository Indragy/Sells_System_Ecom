"""RAG — conhecimento que não está nas planilhas (Fase 4).

Fontes por tenant (condições de fornecedor, regras internas, histórico de
decisões), armazenadas em PostgreSQL + pgvector com filtro por `tenant_id`,
busca híbrida (BM25 + vetorial) com reranking, chunking por tipo de
documento, citação de fonte em toda resposta, e avaliação por recall@k em
`tests/rag_eval/`. Vazio até a Fase 4.
"""
