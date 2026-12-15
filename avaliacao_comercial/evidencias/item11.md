# Item 11: teste de carga de aceite

Data: 15/12/2026. Ambiente: **substituto** (ver PROGRESSO, item 1). Container Linux com 4 núcleos, compartilhado entre o servidor, o gerador de carga, o Redis e o Supabase falsos.

- **Servidor:** o Alfred real (`api/index.py` inteiro, com as mesmas rotas, orçamento de IA, assinatura, isolamento e validador) em uvicorn com 3 processos.
- **IA:** simulada (`scripts/carga_item11/servidor.py`). Responde na hora. Os tokens de entrada são contados como caracteres do prompt ÷ 3,5 (HIPÓTESE, a mesma de `03_unit_economics.md`), e a saída é fixa em 800 tokens.
- **Redis:** `redis-server` real, atrás do protocolo REST do Upstash (`tests/redis_local.py`).
- **Supabase:** um servidor HTTP falso (`scripts/carga_item11/supabase_falso.py`). Contas sintéticas `conta-00000` a `conta-02999`, com planos distribuídos assim: Recruta 10%, Cabo 20%, Essencial 30%, Pro Start 20%, Pro 20%.
- **Dados:** nenhum dado ou chave real. As planilhas são sintéticas: 1.000 SKUs, 365 dias, 3,9 MB (`scripts/gerar_planilhas.py`).

## Comando

```
python scripts/carga_item11/rodar.py                       # análises no mesmo servidor do chat
python scripts/carga_item11/rodar.py --workers-analise 2   # análises em processos separados (como a fila do item 6)
python scripts/carga_item11/rodar.py --analises 0 --contas 300   # só chat
```

O roteiro tem duas fases:

- **Fase A:** 3.000 contas, 1 mensagem cada, 30 por vez, sem contexto.
- **Fase B:** 30 conversas simultâneas de 5 mensagens, cada uma reenviando o contexto assinado de uma análise de 1.000 SKUs (324 KB gzip, 4,3 MB JSON). Ao mesmo tempo rodam 5 análises de 1.000 SKUs.

Saídas: `avaliacao_comercial/logs/carga_item11.json`, `carga_item11_fila_separada.json` e `carga_item11_so_chat.json`.

## Resultado (última execução, depois das correções)

| Medida | Análises no mesmo servidor | Análises separadas (fila) | Só chat |
|---|---|---|---|
| Fase A, 3.000 mensagens: status | 3.000 × 200 | 3.000 × 200 | 300 × 200 |
| Fase A: p50 / p95 / máx | 0,17 / 1,37 / 4,31 s | 0,18 / 1,36 / 3,68 s | 0,27 / 1,60 / 2,51 s |
| Fase A: mensagens que chamaram a IA | 2.997 | 2.996 | — |
| Fase B chat, 150 mensagens com contexto: p50 / p95 / máx | 0,47 / 11,13 / 14,41 s | 1,48 / 8,73 / 11,09 s | 0,84 / 8,20 / 10,51 s |
| Fase B, 5 análises de 1.000 SKUs: p95 | 62,6 s | 32,9 s | — |
| Erros 5xx ou de conexão | 0 | 0 | 0 |

Tempo de servidor por mensagem com o contexto de 1.000 SKUs, num processo sem concorrência (`scripts/carga_item11/tempo_por_mensagem.py`, conta nova a cada vez):

Duas execuções, 3 contas cada:

| Execução | 1ª mensagem | 2ª a 5ª mensagem |
|---|---|---|
| 1 | 209 a 308 ms | 91 a 270 ms |
| 2 | 270 a 672 ms | 95 a 146 ms |

Antes das correções deste item era cerca de 750 ms por mensagem.

## Critérios

| Critério | Resultado | Situação |
|---|---|---|
| p95 do 1º token do chat ≤ 3 s | Sem contexto (fase A, 30 simultâneos): **1,37 s**. Com o contexto de 1.000 SKUs e 30 conversas abertas ao mesmo tempo: **8,2 a 11,1 s** | **NÃO PASSOU neste ambiente**; ver análise abaixo |
| p95 de uma análise de 1.000 SKUs ≤ 60 s | **32,9 s** com a análise fora do processo do chat (arquitetura do item 6); **62,6 s** no mesmo processo | **PASSOU** na arquitetura da fila; não passa se a tela continuar usando a análise síncrona |
| 0 erro 5xx | 0 em todas as execuções (mais de 6.500 pedidos) | **PASSOU** |
| Custo dentro de ±20% da estimativa | Medido: Sonnet com o contexto de 1.000 SKUs, **US$ 0,0487/mensagem** (20.373 tokens de entrada); sem contexto, US$ 0,0263; Haiku, US$ 0,0013. Estimativa: US$ 0,069/mensagem (150 SKUs, 1,5 chamada). Diferença −29% | **NÃO PASSOU** (fora de ±20%, para baixo). A diferença vem de 1 chamada por mensagem medida contra 1,5 estimada. Os dois lados usam o divisor 3,5, que é hipótese: **não verificado** com tokens reais |

### Por que o chat com contexto passa de 3 s aqui

1. O custo por pedido é de 0,1 a 0,7 s no servidor (tabela acima). O que passa de 3 s é a **fila**: 30 conversas abrem ao mesmo tempo, e a primeira mensagem de cada uma custa 0,2 a 0,7 s, porque confere a assinatura do contexto e percorre o validador pela primeira vez. Isso cai em 3 processos que dividem 4 núcleos com o gerador de carga.
2. Na Vercel, o número de instâncias simultâneas e se uma instância Python atende mais de um pedido ao mesmo tempo **não foram verificados**. A documentação consultada em 15/12/2026 pelo índice de documentação da Vercel não respondeu isso.
3. O 1º token real depende também do tempo da Anthropic até o primeiro token. Esse tempo **não foi verificado** porque não há chave de teste. A IA simulada responde em 0 s.
4. O chat responde a mensagem inteira, sem streaming. "1º token" aqui é a resposta completa.

**Como verificar:** repetir o roteiro no preview da Vercel com a chave de teste da Anthropic e medir o p95 e o tempo até o primeiro byte. Hoje `rodar.py` sobe o servidor local; para o preview, ele precisa de um modo `--url` que use contas de teste reais do Supabase da branch em vez das contas `tok-N` do Supabase falso. Esse modo não foi escrito porque depende de como as contas de teste forem criadas. Está em `PENDENCIAS_HUMANAS.md`.

## O que foi encontrado e corrigido

| Achado | Correção | Efeito medido |
|---|---|---|
| **Disjuntor global de IA** (`ALFRED_TETO_CUSTO_IA_GLOBAL_DIA_USD`, padrão US$ 30/dia) abriu com 1.749 das 3.156 mensagens, porque 3.000 mensagens × US$ 0,026 passam de US$ 30 | Nenhuma no código: é a falha fechada funcionando. O roteiro dimensiona o teto (`--teto-global 1000`). **O teto de produção precisa ser dimensionado para o número de contas** (seção 7) | Com o teto dimensionado, 2.996 de 3.000 mensagens usaram a IA |
| 4 mensagens com `sem_redis` (o Redis local demorou a responder sob carga) | Nenhuma: falha fechada (resposta só com as contas, sem 5xx) | — |
| `historico.preparar_pedidos_para_upsert` usava `iterrows` | Vetorizado; saída idêntica conferida em 101.758 linhas | 4,6 s → 0,58 s |
| O RAG reindexava os arquivos para cada conta | Índice geral compartilhado por contas sem arquivos próprios, cache por (mtime, tamanho), limite de 256 índices | CPU do chat sem contexto: 115 → 34 ms |
| Cache de login e de assinatura limpava tudo ao passar de 1.000 itens | Poda dos vencidos e depois dos mais antigos, limite de 20.000 | — |
| O validador percorria 4 milhões de nós recursivamente | Percurso iterativo em lote, com cache por texto; resultado igual ao anterior conferido | — |
| A assinatura do contexto era conferida e refeita a cada mensagem | Cache de bytes já conferidos (só resultados positivos); o contexto sem mudança não é reassinado | — |
| O validador percorria o mesmo contexto 2 vezes por mensagem | Reaproveita o percurso só para o MESMO objeto conferido (`is`), pela impressão digital dos bytes assinados; o teste prova o mesmo veredito | Validador: 345 → 82 ms por mensagem |
| A resposta devolvia o contexto de 4 MB a cada mensagem, mesmo sem mudança | O contexto só volta quando muda; o navegador mantém o seu (`index.html` só troca quando o campo vem) | Chat só, p50: 1,62 → 0,84 s |
| Atraso de cerca de 40 ms por chamada nos servidores falsos (Nagle) | `disable_nagle_algorithm` (só no ambiente de teste) | — |

## Testes

```
ruff check . && ruff format --check src api          -> ok
pytest tests --cov=src --cov=api --cov-fail-under=85 -> 879 passed, 2 skipped; cobertura 90,42%
pytest auditoria_100usuarios/test_ataques.py         -> 73 passed
```

Testes novos:

- `tests/test_rag.py`: 3 testes (índice compartilhado, limite do cache, arquivo alterado reindexa).
- `tests/test_auth.py`: poda do cache.
- `tests/test_contexto_assinado.py`: cache só de resultados positivos.
- `tests/test_validador_ia.py`: percurso reaproveitado só para o mesmo objeto, com o mesmo veredito.
- `tests/test_api_chat.py`: contexto sem mudança não volta nem é reassinado; contexto mudado volta reassinado.

`tests/test_performance.py` (3.000 SKUs, limite de 5 s) oscila com cobertura nesta máquina, já desde o item 10. O limite não foi alterado. Nesta execução passou.
