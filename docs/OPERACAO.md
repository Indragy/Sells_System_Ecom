# Operação do Alfred — tempos, retentativas e falhas

Tudo configurável por variável de ambiente; valores padrão em `src/config_ia.py`.

## Tempos

| O quê | Padrão | Variável |
|---|---|---|
| Tempo máximo da função na Vercel | 60 s | `vercel.json` → `functions["api/index.py"].maxDuration` |
| Orçamento de tempo de um pedido de chat (planilhas + cálculo + IA) | 50 s | `ALFRED_ORCAMENTO_SEGUNDOS` |
| Margem para montar a resposta depois da IA | 3 s | fixo em `api/index.py` |
| Tempo limite de uma chamada de chat à IA | 25 s | `ALFRED_TIMEOUT_IA_CHAT` |
| Tempo limite do relatório completo (linha de comando) | 90 s | `ALFRED_TIMEOUT_IA_RELATORIO` |
| Retentativas automáticas da IA (rede, 429, 5xx) | 1 | `ALFRED_RETENTATIVAS_IA` |
| Mínimo de tempo restante para chamar a IA | 5 s | fixo em `src/config_ia.py` |

Regra: cada chamada à IA usa `min(tempo limite, tempo que sobra do orçamento)`
e só faz retentativa se ela também couber no que sobra. Se não sobra o
mínimo, a IA nem é chamada.

## O que o usuário vê em cada falha

| Situação | Resposta |
|---|---|
| IA fora do ar, recusou ou estourou o tempo, **com planilhas** | Resumo e os 3 documentos calculados pelo Alfred, com aviso de que nada foi escrito pela IA (relatório parcial) |
| Idem, **sem planilhas** | Erro 502 com mensagem amigável (sem detalhe técnico) |
| Orçamento de tempo acabou antes da IA | Igual à linha 1, motivo `orcamento_de_tempo_esgotado` no registro |
| IA citou número, data ou SKU que não existe nos dados | Texto da IA descartado; sai a versão calculada, com aviso (`src/validador_ia.py`) |
| Planilha com linhas ruins | As linhas válidas são analisadas; as ruins aparecem em "linhas rejeitadas" com arquivo, linha e motivo |
| Erro interno do Alfred | Erro 500 que não culpa a IA; detalhe só no registro do servidor |

## Registro por execução (evento `uso_ia`)

Modelo, número de chamadas, tokens de entrada/saída/cache, custo estimado em
US$ (tabela de preços em `src/config_ia.py`, consultada em 10/11/2026), se a
IA falhou e por quê, e se a resposta foi descartada pela conferência.
Nunca registra a mensagem, a resposta nem o conteúdo das planilhas.

## Pendente de validação pelo dono

`vercel.json` passou do formato antigo (`builds`) para `functions` +
`rewrites`, que é o único em que a Vercel aceita `maxDuration`. Isso só
pode ser confirmado num deploy: depois de publicar, abra a página inicial,
faça login e envie as 3 planilhas de exemplo.
