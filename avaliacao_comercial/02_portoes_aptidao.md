# Portões de aptidão comercial (G1 a G15)

[B] = bloqueante. Qualquer [B] em FALHOU ou NÃO VERIFICADO torna o produto INAPTO.

| Portão | Status | Evidência | Gravidade |
|---|---|---|---|
| G1 [B] Isolamento em banco real | **NÃO VERIFICADO** | Código: 47 ataques bloqueados em 2 rodadas (`auditoria_100usuarios/logs/ataques_final.txt`). Postgres real com os papéis do Supabase: `anon` e `authenticated` negados nas 6 tabelas (`auditoria_100usuarios/logs/rls_postgres.txt`). Falta o Supabase real (PostgREST e Auth): o script existe (`eval/fase2/isolamento_supabase.py`) e nunca rodou num projeto | BLOQUEANTE |
| G2 [B] Deploy comprovado com rollback | **FALHOU** | Nenhum deploy comprovado (`docs/OPERACAO.md:39-44`). Rollback só no plano de incidente (`docs/RESPOSTA_A_INCIDENTE.md`) | BLOQUEANTE |
| G3 [B] Cobrança por assinatura | **NÃO VERIFICADO** | 22 testes com banco falso: assinatura do webhook validada, idempotente, ordem de eventos, inadimplência e cancelamento bloqueiam (`tests/test_assinatura.py:130-357`). Teste grátis desligado por padrão (`.env.example:17`). Nunca exercitado no Stripe real, nem em modo teste | BLOQUEANTE |
| G4 [B] Custo de IA limitado por cliente e no total | **FALHOU** | Teto de US$ 2/dia por empresa (`cota_ia.py:20-24`), mas: (a) checado antes e somado depois (`rotas/chat.py:225`, `:315`), então pedidos simultâneos passam; (b) `/api/report` chama a IA sem teto (`rotas/analises.py:317-341`); (c) **sem teto global**; (d) o teto padrão (R$ 330/mês por conta) é **maior que o preço do plano Essencial** (R$ 97). Comportamento na falha da API: definido e testado | BLOQUEANTE |
| G5 Carga 25 simultâneos e análise longa | **FALHOU** | 25 simultâneos: p95 de 87 s, 14 acima de 60 s; sem fila; requisição de 12 MB e resposta de até 17,8 MB contra o limite de 4,5 MB da Vercel (`auditoria_100usuarios/RELATORIO.md` §3) | ALTA |
| G6 Prompt injection e upload | **NÃO VERIFICADO** | Na camada de código passou: 11 casos de injection + upload (.exe, .xlsm, tamanho, ZIP bomba, `../`, fórmula), sem vazamento (`auditoria_100usuarios/test_ataques.py`). Com o modelo real: não rodado (sem chave) | ALTA |
| G7 Monitoramento e alerta | **FALHOU** | Health check só devolve `ok` (`rotas/paginas.py:160-162`); Sentry opcional e não configurado; sem alerta; custo de IA por cliente só no log (`uso_ia`) | ALTA |
| G8 [B] LGPD | **FALHOU** | `/privacidade` sai com 12 "pendente" e 11 "não configurada": faltam razão social, CNPJ, endereço e DPO (`conta.py:33-40`). Exclusão de conta apaga as 6 tabelas (`conta.py:28-35`). Retenção documentada (`docs/PRIVACIDADE_E_RETENCAO.md`). Contratos com operadores: NÃO ENCONTRADO | BLOQUEANTE |
| G9 [B] Cálculos e previsão | **FALHOU** | Regra de reposição: 10 de 11 casos batem com a conta independente; 1 diverge 10% (pouco histórico). Previsão **pior que a média móvel** em venda estável (WAPE 8,1% contra 4,3%) e sazonal (12,8% contra 10,1%), com viés de −29% antes da Black Friday, **sem limitação explícita ao usuário** (`01_analise_4_pilares.md` §1.1) | BLOQUEANTE |
| G10 Ativação em menos de 30 min sem ajuda | **NÃO VERIFICADO** | Sem usuário real. Fluxo lido no código: 7 passos (abaixo). Atrito principal: a planilha de fornecedores é obrigatória (`ingest.py:275-293`) e nenhum ERP a exporta pronta | MÉDIA |
| G11 [B] Valor real em 1 a 3 lojas | **FALHOU** | Nenhum dado de loja real no repositório; todos os resultados vêm de dados fictícios (`README.md:97`, `scripts/generate_data.py:79`) | BLOQUEANTE |
| G12 Unit economics positivos | **FALHOU** | Essencial R$ 97: margem −145% no uso médio e −263% no pior caso, com a arquitetura atual; +23% depois de corrigir o prompt, mas LTV/CAC de 1,2 (`03_unit_economics.md`) | ALTA |
| G13 Oferta definida | **FALHOU** | Existe proposta (`docs/OFERTAS.md`: persona, promessa, preço-teste, validação), mas o preço do Essencial dá margem negativa e nenhum preço foi testado com cliente | MÉDIA |
| G14 Defensabilidade | **FALHOU** | O UpSeller, integrador que o próprio público usa, já tem "Sugestão de Compra" com histórico de vendas, estoque em trânsito, regras de fornecedor, cálculo diário e geração de pedido ([upseller.com/pt/help-doc-article-3164](https://upseller.com/pt/help-doc-article-3164), 07/12/2026). O Magiic faz reposição de Full do Mercado Livre ([magiic.com.br](https://magiic.com.br/blog/reposicao-de-estoque-mercado-livre-full-magic), 07/12/2026). O Bling tem alerta de estoque mínimo e ordem de compra ([blog.bling.com.br](https://blog.bling.com.br/funcionalidades-bling-que-voce-precisa-conhecer/), 07/12/2026). O Alfred não tem integração, nem histórico próprio do cliente, nem rotina de compra dentro dele | ALTA |
| G15 Canal comprovável | **NÃO VERIFICADO** | Plano de 5 a 10 conversas em `docs/OFERTAS.md`; nenhuma rodada | MÉDIA |

**Resultado:** 0 de 15 passaram. 7 dos 8 bloqueantes falharam ou não foram verificados (G1 e G3 só não foram verificados; os outros 5 falharam).

## G10: fluxo de ativação lido no código

1. Página inicial e cadastro com e-mail e senha (`public/auth.js:187`, `signUp`). Abandono provável: confirmação de e-mail.
2. Checkout do Stripe com cartão, mesmo no teste grátis (`assinatura.py:141-143`). Abandono provável: **cartão antes de ver valor**.
3. Abrir o chat (`/app`).
4. Baixar os modelos de planilha (`/modelos/{vendas,estoque,fornecedores}.csv`).
5. Exportar vendas e estoque do ERP ou marketplace. Abandono provável: formato e período.
6. **Montar à mão a planilha de fornecedores** (SKU, fornecedor, lead time, pedido mínimo, custo). Abandono mais provável: com 100 SKUs, isso leva horas, não minutos (HIPÓTESE).
7. Enviar as 3 planilhas e ler a lista de compras.

Hipótese: os 30 minutos só são viáveis para quem já tem a planilha de fornecedores. Para validar: 3 lojistas reais cronometrados, sem ajuda.
