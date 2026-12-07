# INAPTO para comercializar — nota geral 33/100

| Pilar | Nota |
|---|---|
| Aprendizado | 3/10 |
| Orquestração | 6/10 |
| Memória | 5/10 |
| Conhecimento | 5/10 |

- **Fórmula da nota geral:** média dos pilares (4,75/10) × 70% + portões que passaram (0 de 15) × 30%.
- **Portões:** 0 de 15 passaram. Dos 8 bloqueantes, 5 falharam e 2 não foram verificados. Detalhe em `02_portoes_aptidao.md`.
- **Nem piloto controlado:** G4 (custo de IA), G8 (LGPD) e G9 (cálculo e previsão) falharam.

## 5 maiores bloqueios

1. **A previsão perde para a média móvel simples** em venda estável (WAPE 8,1% contra 4,3%) e sazonal (12,8% contra 10,1%), e chega à Black Friday com viés de −29%. Há três causas no código (`forecast.py:49`, `:208-240`, `:375`, `:713-715`), e nada disso é avisado ao usuário. O cálculo de reposição em si está certo.
2. **O custo de IA não fecha.** A análise inteira vai para o prompt (68 mil a 20 milhões de caracteres), loja acima de ~850 SKUs fica sem IA, e o teto de US$ 2/dia (R$ 330/mês no pior caso) é maior que o preço do Essencial (R$ 97). O teto é furável por concorrência, não há teto global, e `/api/report` não tem teto.
3. **Zero evidência com loja real.** Todo resultado vem de dados fictícios. Nenhum número de resultado pode ir no anúncio.
4. **Infraestrutura não comprovada.** Sem deploy, sem Supabase real, sem Stripe real. Com 25 simultâneos, o p95 fica em 87 s contra o teto de 60 s, e as requisições e respostas passam do limite de 4,5 MB da Vercel.
5. **LGPD incompleta:** política sem controlador, sem DPO e sem operadores listados.

Alerta de negócio (G14, não bloqueante): o **UpSeller**, que o próprio público usa, já tem "Sugestão de Compra" com trânsito, regras de fornecedor e geração de pedido. Hoje o Alfred é **uma feature com um redator de IA**, não uma categoria. Ele só se defende provando, com o backtest da própria loja, que sugere melhor que o ERP, e sendo dono do fluxo inteiro.

## 5 maiores forças

1. **A regra de reposição está correta:** 6 de 6 casos de conferência independente, mais lote econômico, Croston, trânsito, pedido mínimo e caixa.
2. **A IA não inventa número:** o validador barra número falso, e se a API cai o usuário recebe as contas, não um erro.
3. **Isolamento por empresa no código:** 47 ataques bloqueados; no Postgres, os papéis públicos não leem nenhuma tabela.
4. **Base de segurança sólida:** 0 vulnerabilidades em dependências, 0 segredos no histórico, cofre AES-256-GCM, logs mascarados, webhook do Stripe validado e idempotente.
5. **Venda intermitente:** o Alfred vence os baselines (WAPE 50% contra 66%). Os 733 testes passam de forma estável.

## Caminho

`04_plano_ficar_apto.md`:
- cerca de 10 a 12 dias para o **piloto controlado** (itens 1 a 9);
- cerca de 17 a 21 dias para **apto a comercializar**.

O plano de escala (`05_...`) é condicional a isso.
