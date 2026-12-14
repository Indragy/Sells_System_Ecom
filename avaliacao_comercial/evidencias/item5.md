# Item 5 (A): roteamento Haiku/Sonnet

Data: 2026-12-14. Ambiente: substituto (sem chave da Anthropic).

## O que mudou

- `src/roteador_ia.py` (novo): Haiku só para mensagem curta (até 280 caracteres), sem planilha nova e sem pedido de raciocínio (estratégia, negociação, "por que", comparação, plano, margem, Black Friday...). **Até o aceite passar, o Haiku vale só para Recruta e Cabo** (`ALFRED_HAIKU_PLANOS`, padrão `recruta,cabo`), que é o que o plano manda fazer quando o aceite falha. `ALFRED_ROTEADOR_IA=0` desliga.
- `src/rotas/chat.py`: lê o plano uma vez (do banco, item 4), escolhe o modelo e passa para o orçamento (item 3).
- `src/ai_report.py`: histórico = últimas 6 trocas (12 mensagens, já existia) **+ resumo** do começo da conversa, montado em Python, sem números e com no máximo 800 caracteres (número antigo nunca vira fonte para a IA).
- O LLM nunca calcula: os números vêm das ferramentas e do Python e cada resposta é conferida (`_conferir_resposta_ia`, já existia); o roteador só escolhe quem escreve o texto.
- Cache do prompt: o `system` já ia com `cache_control` (`src/ia_prompts.py:249`); as ferramentas vêm antes dele no prefixo, então também entram no cache. Teste novo garante que continua assim.
- `eval/aceite_roteador/aceite.py` (novo): 60 perguntas sobre os dados fictícios de `data/`, Haiku contra o modelo principal.

## Critério "pronto quando"

Aceite de 60 perguntas: **NÃO VERIFICADO**. Precisa de chave de teste da Anthropic (seção 7).

```
env -u ANTHROPIC_API_KEY python eval/aceite_roteador/aceite.py
não verificado: sem ANTHROPIC_API_KEY
(saída 2)
```

Como verificar: com a chave de teste no ambiente, `python eval/aceite_roteador/aceite.py`. Passa com 0 resposta do Haiku descartada pela conferência e concordância >= 90%. Se passar, ampliar `ALFRED_HAIKU_PLANOS`; se falhar, deixar como está (Recruta e Cabo). Custo estimado da rodada: 120 chamadas, US$ 1 a 3 (não verificado).

Testes do que dá para provar sem a chave:

```
python -m pytest -q -p no:cacheprovider tests/test_roteador_ia.py
15 passed
```
(roteamento por plano e tipo de pergunta; Haiku fora do Recruta/Cabo bloqueado; configuração; 6 trocas + resumo sem números; a chamada leva o resumo e o modelo escolhido; prompt do sistema cacheado.)
