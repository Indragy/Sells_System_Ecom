# Item 6 (D): fila de análises com upload direto

Data: 2026-12-14. Ambiente: **substituto** (Supabase falso em memória nos testes; Postgres 16 local para a fila em SQL; cálculo real nas planilhas fictícias). Não exercitado no Supabase Storage nem na Vercel (G2, seção 7).

## O que mudou

- `src/fila_analises.py` (novo) e `src/rotas/fila.py` (novo):
  - `POST /api/analises/jobs` → cria o job e devolve 1 link de upload assinado por arquivo (balde privado `planilhas`, caminho `<tenant>/<job>/<n>_<nome>`, até 5 arquivos, CSV/XLSX/ZIP, nome saneado);
  - `POST /api/analises/jobs/{id}/iniciar` → job vai para a fila e é processado logo depois da resposta;
  - `GET /api/analises/jobs/{id}` → status e resultado (contexto assinado, igual ao do chat);
  - `GET /api/interno/trabalhador-analises` → trabalhador para o agendador (exige `CRON_SECRET`).
  - O trabalhador baixa, confere o tamanho (20 MB), calcula sem IA, grava o resultado e **apaga os arquivos brutos**. 1 análise em andamento por conta.
- `supabase/migrations/20261214160000_fila_analises.sql`: tabela `analise_jobs` (RLS), função `pegar_job_analise()` com `for update skip locked` (job preso por mais de 6 min volta à fila; na 3ª tentativa vira erro), balde `planilhas` privado com limite de 20 MB (só se o schema `storage` existir).
- `vercel.json`: `maxDuration` 60 → 300 s. A memória de 4 GB, com Fluid Compute, é definida no painel da Vercel (documentação da Vercel, `project-configuration/vercel-json`): pendência da seção 7.

## Critério "pronto quando"

### 5 análises simultâneas sem timeout: PASSOU (local)

```
python scripts/carga_fila_analises.py
vendas.csv: 20.0 MB; limite por análise: 300 s
5 processos: cada análise (s) = [9.5, 9.6, 9.8, 10.1, 9.2]; total 11.7 s; pico de memória 304 MB
5 threads, 1 processo: cada análise (s) = [47.4, 45.8, 45.3, 46.3, 46.9]; total 54.1 s; pico de memória 1213 MB
RESULTADO: PASSOU
```
1.000 SKUs, 521 mil linhas de venda, dados fictícios. Mesmo no pior caso (as 5 na mesma instância), 54 s e 1,2 GB, abaixo de 300 s e 4 GB. Tempo na Vercel: **não verificado**.

### Arquivo de 20 MB aceito: PASSOU

`test_arquivo_de_20_mb_aceito_e_acima_recusado`: 20 MB exatos → `concluida`; 20 MB + 1 byte → `erro` com "20 MB". O cálculo real de 20 MB está na carga acima.

### Outros testes

```
python -m pytest -q -p no:cacheprovider tests/test_fila_analises.py   -> 8 passed
bash scripts/testar_migracoes.sh  -> "fila de análises (skip locked, job preso): ok"
suíte completa -> 829 passed, 2 skipped; ataques 46 passed
```
Fluxo completo com arquivos apagados; outra conta não vê nem inicia o job; nome `../../outra-loja/vendas.csv` vira caminho dentro da própria conta; tipo errado e mais de 5 arquivos recusados; 1 análise por vez por conta; 5 trabalhadores simultâneos não pegam o mesmo job.

## O que falta

- **Tela**: o navegador ainda manda as planilhas por `/api/chat` (limite de 4 MB). Falta a tela usar o fluxo novo quando o arquivo passar de 4 MB (pedir links, `PUT` no link, iniciar, consultar o status e mandar o `analysis_context` no chat). Não feito: precisa de teste no navegador contra o Storage de verdade.
- Criar o balde no Supabase de teste, ajustar a memória no painel da Vercel e agendar o trabalhador (seção 7).
