# Item 8 (E): segurança

**Critério:** tipo de arquivo, limite de linhas, injeção de fórmula, colunas permitidas, processamento só no trabalhador, 20 frases de injeção de prompt, ferramentas só de leitura, confirmação humana em ações que gastam, logs sem conteúdo e `audit_log`. Testes rodando no CI.
**Status:** concluído no ambiente substituto. O pentest externo continua na seção 7.

| Exigência | Como ficou | Teste |
|---|---|---|
| Tipo de arquivo | `ingest._conferir_tipo` confere a assinatura dos bytes antes de abrir: .xlsx = zip; .xls = OLE (ou zip); CSV sem byte nulo. Um executável renomeado é recusado. | `test_ataques.py::test_seg04` |
| Limite de linhas | `ALFRED_MAX_LINHAS_PLANILHA`, padrão 500.000 por planilha; acima disso a planilha é recusada com aviso. Os limites de tamanho e de zip bomb já existiam (`test_limites_upload.py`). | `test_seg05` |
| Injeção de fórmula | Já existia: `exportacao._sem_formula` neutraliza `= + - @ \t \r`. | `test_ataques.py` (exportação CSV sem célula `=`) |
| Colunas permitidas | Uma coluna fora da lista (ex.: e-mail de cliente) não chega à IA nem à resposta. | `test_seg06` |
| Só o trabalhador lê planilha grande | `rotas/fila.py` não importa `ingest` nem `pandas`; quem lê é o trabalhador. | `test_fila_analises.py::test_rota_da_fila_nao_le_planilha_so_o_trabalhador_le` |
| 20 frases de injeção | Nas 20 frases (planilha), o modelo falso "obedece": tenta apagar memória, gravar memória e chamar uma ferramenta inexistente (`assinar_plano`). A memória não muda, a frase só aparece dentro do bloco não confiável e as chamadas são recusadas. | `test_seg01` (×20) |
| Ferramentas | A lista das 19 ferramentas é fixa no teste: ferramenta nova obriga a revisar a classificação. Delas, 12 são de cálculo/leitura, 3 simulam só dentro da conversa e 4 gravam só dentro da própria loja (rascunho e memória). Memória só muda quando a **mensagem da pessoa** pede. Nenhuma ferramenta importa Stripe ou cliente HTTP. | `test_seg03`, `test_seg02`, `test_memoria_empresa.py` |
| Confirmação humana para gastar | Nenhuma ferramenta da IA gasta dinheiro. Assinar ou trocar de plano só acontece pelo checkout do Stripe, aberto por clique da pessoa (`/api/conta`). | `test_seg03` |
| Logs sem conteúdo | Com texto-canário na mensagem e na planilha, nada aparece em stdout/stderr, nem no caminho de erro. | `test_seg07` |
| `audit_log` | Migração `20261215100000_audit_log.sql`: só inserção (UPDATE/DELETE recusados), RLS e anon sem acesso. `src/auditoria.py` grava só metadados de chaves conhecidas. Registra: assinatura alterada ou reconciliada, decisões registradas ou fechadas, exportação, memória ensinada ou esquecida, análise enfileirada. | `test_seg02`, `test_seg08`, `scripts/testar_migracoes.sh` ("audit_log só inserção e fechado ao anon: ok") |

## Comandos e saída (2026-12-15)
```
python -m pytest -q -p no:cacheprovider auditoria_100usuarios/test_ataques.py   -> 73 passed
python -m pytest -q -p no:cacheprovider                                         -> 831 passed, 2 skipped
python -m pytest -q tests --cov=src --cov=api --cov-fail-under=85               -> 90,14%
bash scripts/testar_migracoes.sh                                                -> 13 migrações x2 sem erro; todas as checagens ok
```
O CI (`.github/workflows/ci.yml`) já roda `auditoria_100usuarios/test_ataques.py` e `tests/` em todo push.

## Limites (não verificado)
- O modelo é falso nos testes, então eles provam a camada de código (o que a IA consegue fazer), não a obediência do modelo real. Para verificar a obediência, é preciso rodar as 20 frases contra a API real com chave de teste (seção 7).
- Pentest externo: seção 7.
- Se a gravação do `audit_log` falhar, a ação do usuário não é bloqueada; a falha vira log de erro e vai ao Sentry. A escolha foi não derrubar a ação, porque o isolamento e a cobrança são validados antes. Isso fica registrado como decisão.
