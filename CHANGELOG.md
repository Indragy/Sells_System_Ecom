# Changelog

## Fase II — prova de conhecimento e atualização (2026-12-02)

Prova de 1000 pontos em `eval/fase2/` (prova, gabarito, rubrica, executor, notas
por ciclo e evidências). Ciclo 1: 388. Ciclo 4: 745 (corretor endurecido após revisão independente), o máximo possível
sem a chave da IA: as 12 questões de IA (255 pontos) ficaram bloqueadas.

### Segurança e privacidade
- **Logs mascaram segredos:** valores de variáveis sensíveis e formatos de chave
  (Anthropic, Stripe, JWT, Mercado Livre, Bearer) viram `[segredo removido]`,
  inclusive no Sentry (`before_send`).
- **Cofre (`src/cofre.py`):** AES-256-GCM, amarrado à empresa e ao campo. Guarda:
  - tokens de Mercado Livre, Shopee e Upseller (`/api/integracoes`: só entram,
    saem mascarados, revogação e rotação);
  - contatos de fornecedores.
  - Exige `ALFRED_CHAVE_COFRE` fora do modo local.
- **LGPD:**
  - `dados_empresa` passou a entrar na exportação e na exclusão de conta;
  - política de retenção em `docs/PRIVACIDADE_E_RETENCAO.md`.
- **Banco:** migration `20261202120000` revoga o acesso direto de anon e
  authenticated a `dados_empresa`, igual às outras tabelas.
- **Troca da chave do cofre:** `scripts/recifrar_cofre.py` decifra tudo com a chave antiga
  e cifra com a nova, conferindo cada registro. É tudo ou nada: sem `--aplicar` só confere.
- **Teste de isolamento no Supabase real:** `eval/fase2/isolamento_supabase.py`, só para
  branch, com trava pelo ref do projeto. Ele limpa o que cria e reprova (sem quebrar) se
  uma empresa ler dado de outra.
- **Plano de incidente:** `docs/RESPOSTA_A_INCIDENTE.md` (revogação em massa, por chave).

### Cálculo (sempre em Python; a IA só chama)
- **Cotação:** alerta de fornecedor único (`alerta_fornecedor_unico`), achado pela revisão independente.
- **Margem negativa:** prejuízo por unidade bloqueia a compra sempre, mesmo sem margem mínima configurada.
- **Novas contas:**
  - lote econômico (EOQ);
  - custo com IPI e ICMS-ST a partir das alíquotas informadas (alíquota que falta vira lacuna);
  - estoque compartilhado entre canais (alocação, ruptura, venda sem estoque);
  - curva XYZ.
- **Marketing (`src/marketing.py`):**
  - ACOS, ROAS, TACoS, CTR, CVR, CPC, ticket médio, CAC e LTV;
  - escalar, otimizar ou pausar pelo ACOS de equilíbrio;
  - recompra bloqueada para produto que depende de anúncio deficitário;
  - leitura de relatório de ads colado.
- **Novas ferramentas da IA em todos os modos:** `analisar_anuncios`, `metricas_anuncios`,
  `custo_aquisicao_fiscal`, `alocar_estoque_canais`, `lote_economico`.

### Perfis de público
- Cinco perfis (iniciante, intermediário, avançado, profissional, expert), em
  `src/perfis.py`. Mudam a forma da resposta, nunca os números nem as travas.
- Onboarding de 4 perguntas (`/api/perfil/onboarding`), perfil salvo por empresa e
  troca manual no chat ("Seu nível").
- Combina com qualquer modo.

### Fornecedores
- Cadastro em `src/fornecedores.py`, `/api/fornecedores` e na aba Fornecedores em /ferramentas, com:
  - contatos cifrados;
  - histórico de preço e lead time;
  - scorecard de preço, prazo, qualidade e confiabilidade (dimensão sem dado não é inventada);
  - alternativas e alerta de fornecedor único;
  - rascunho de cotação para o comprador enviar. O Alfred não envia mensagens.

### Testes
- `tests/test_fase2.py`: cada falha da prova virou teste de regressão.
