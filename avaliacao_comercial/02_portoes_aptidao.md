# Portões de aptidão comercial (G1 a G15)

[B] = bloqueante. Qualquer [B] em FALHOU ou NÃO VERIFICADO torna o produto INAPTO.

Reavaliação de 15/12/2026 (item 12 do plano "Alfred pronto", branch `feat/alfred-pronto`). A coluna "Antes" é a avaliação de 07/12/2026. "Ambiente substituto" significa:

- Postgres 16 local com os papéis do Supabase;
- `redis-server` real atrás do protocolo do Upstash;
- Stripe, Supabase e IA simulados.

Ele prova o código, não a infraestrutura real (ver `PROGRESSO.md`, item 1).

| Portão | Antes | Agora | Evidência | O que falta | Gravidade |
|---|---|---|---|---|---|
| G1 [B] Isolamento em banco real | NÃO VERIFICADO | **NÃO VERIFICADO** | RLS por `app_metadata.tenant_id`, que o usuário não edita. 73 ataques passam e rodam no CI. Postgres local com os papéis do Supabase: `anon` e `authenticated` negados (`evidencias/item2.md`) | Rodar os ataques e `eval/fase2/isolamento_supabase.py` contra a branch do Supabase (seção 7) | BLOQUEANTE |
| G2 [B] Deploy comprovado com rollback | FALHOU | **FALHOU (bloqueado, seção 7)** | Não há projeto de preview na Vercel nem branch do Supabase neste ambiente | Ambiente de teste, deploy de preview e rollback ensaiado (`PENDENCIAS_HUMANAS.md`) | BLOQUEANTE |
| G3 [B] Cobrança por assinatura | NÃO VERIFICADO | **NÃO VERIFICADO** | 43 testes (`evidencias/item4.md`): plano gravado só pelo webhook, price desconhecido vira Recruta, inadimplente bloqueado na hora e Recruta depois de 5 dias, webhook idempotente (também no Postgres), reconciliação diária | Roteiro no Stripe em modo teste e `ALFRED_PLANO_POR_PRICE` (seção 7) | BLOQUEANTE |
| G4 [B] Custo de IA limitado por cliente e no total | FALHOU | **PASSOU (ambiente substituto)** | Reserva atômica em Lua no Redis, antes da chamada. Teto do mês = 20% do preço, nunca ultrapassado. Cotas por plano. `/api/report` removida. Disjuntor global com chave de desligar. Sem Redis, nenhuma IA (`evidencias/item3.md`). Na carga com 3.000 contas o disjuntor global abriu de verdade (US$ 30/dia) e bloqueou sem erro (`evidencias/item11.md`) | Repetir no Upstash de teste. Dimensionar `ALFRED_TETO_CUSTO_IA_GLOBAL_DIA_USD` para o número de contas. Custo real por mensagem: **não verificado** (divisor de tokens é hipótese) | BLOQUEANTE |
| G5 Carga simultânea e análise longa | FALHOU (p95 87 s) | **FALHOU (melhorou muito)** | 3.000 contas: 0 erro 5xx. Sem contexto, 30 simultâneos: p95 1,37 s. Análise de 1.000 SKUs pela fila: p95 32,9 s. **Chat com contexto de 1.000 SKUs e 30 conversas abertas ao mesmo tempo: p95 8,2 a 11,1 s** numa máquina de 4 núcleos. O servidor gasta 0,1 a 0,7 s por mensagem; o resto é fila (`evidencias/item11.md`). A tela já manda planilhas acima de 3,5 MB pela fila, direto ao Storage (testado em navegador, com Storage simulado) | Carga no preview da Vercel com o modelo real e com o Storage de verdade | ALTA |
| G6 Prompt injection e upload | NÃO VERIFICADO | **NÃO VERIFICADO** | Camada de código: 73 ataques, 20 frases de injeção, ferramentas só de leitura, `audit_log` só inserção (`evidencias/item8.md`) | As 20 frases contra o modelo real e pentest externo | ALTA |
| G7 Monitoramento e alerta | FALHOU | **PARCIAL** | Alertas de custo de IA acima de 10% da receita, 5xx, fila atrasada, webhook com falha e monitor cego. Disparo testado com Sentry falso. `/api/health/completo` (`evidencias/item9.md`) | `SENTRY_DSN`, regras de notificação e agendamento do cron (seção 7) | ALTA |
| G8 [B] LGPD | FALHOU | **FALHOU (código pronto)** | `/privacidade` com os 6 operadores, transferência internacional e prazos. Exclusão ao cancelar (30 dias). Retenção de 1 a 12 meses. A exclusão pelo titular apaga também a fila e as planilhas (`evidencias/g8.md`) | Razão social, CNPJ, endereço, DPO, DPAs aceitos e revisão jurídica (seção 7) | BLOQUEANTE |
| G9 [B] Cálculos e previsão | FALHOU | **PASSOU (dados sintéticos)** | Método por SKU pelo menor erro recente. WAPE do Alfred contra o melhor baseline: estável 4,0 × 4,3; sazonal 3,5 × 4,2; intermitente 22,7 × 23,9. Viés de novembro +0,6%. Método escolhido e erro recente aparecem no resultado, com aviso (`evidencias/item10.md`). SKU novo: 7,8 contra 6,0 da média de 28 dias (limitação registrada). O caso de reposição que divergia 10% com pouco histórico não foi reexaminado | Confirmar em loja real (G11) | BLOQUEANTE |
| G10 Ativação em menos de 30 min | NÃO VERIFICADO | **NÃO VERIFICADO** | Sem mudança no fluxo (abaixo) | 3 lojistas cronometrados | MÉDIA |
| G11 [B] Valor real em 1 a 3 lojas | FALHOU | **FALHOU** | Tudo continua em dados sintéticos | Piloto com lojas reais (seção 7) | BLOQUEANTE |
| G12 Unit economics positivos | FALHOU | **NÃO VERIFICADO** | O custo de IA por conta é limitado a 20% do preço do plano (G4), então a IA não deixa a margem bruta negativa. Medido na carga, com o divisor 3,5 (HIPÓTESE): US$ 0,026 por mensagem Sonnet sem contexto e US$ 0,049 com contexto de 1.000 SKUs, contra US$ 0,069 estimado. Taxas do Stripe, infraestrutura por conta, CAC e churn continuam hipóteses (`03_unit_economics.md`). O preço do Essencial diverge: R$ 97 no documento e R$ 147 em `orcamento_ia.PLANOS` | Medir tokens reais (`count_tokens`) e definir o preço | ALTA |
| G13 Oferta definida | FALHOU | **FALHOU** | Sem mudança: nenhum preço testado com cliente | Teste de preço | MÉDIA |
| G14 Defensabilidade | FALHOU | **FALHOU** | Sem mudança | Integração e backtest na loja do cliente | ALTA |
| G15 Canal comprovável | NÃO VERIFICADO | **NÃO VERIFICADO** | Sem mudança | 5 a 10 conversas | MÉDIA |

**Resultado:** 2 de 15 passaram, os dois com ressalva de ambiente: G4 no substituto e G9 em dados sintéticos. Dos 7 bloqueantes:

- passaram: G4 e G9;
- não verificados: G1 e G3, ambos à espera do ambiente de teste;
- falharam: G2, G8 e G11.

O produto continua **INAPTO**.

**Piloto controlado** (pede G1, G3, G4, G8 e G9): o que falta não é código. G1 e G3 dependem do ambiente de teste. G8 depende de CNPJ, DPO e DPAs. Tudo isso está em `PENDENCIAS_HUMANAS.md`.

## G10: fluxo de ativação lido no código

1. Página inicial e cadastro com e-mail e senha (`public/auth.js:187`, `signUp`). Abandono provável: confirmação de e-mail.
2. Checkout do Stripe com cartão, mesmo no teste grátis (`assinatura.py:141-143`). Abandono provável: **cartão antes de ver valor**.
3. Abrir o chat (`/app`).
4. Baixar os modelos de planilha (`/modelos/{vendas,estoque,fornecedores}.csv`).
5. Exportar vendas e estoque do ERP ou marketplace. Abandono provável: formato e período.
6. **Montar à mão a planilha de fornecedores** (SKU, fornecedor, lead time, pedido mínimo, custo). Abandono mais provável: com 100 SKUs, isso leva horas, não minutos (HIPÓTESE).
7. Enviar as 3 planilhas e ler a lista de compras.

Hipótese: os 30 minutos só são viáveis para quem já tem a planilha de fornecedores. Para validar: 3 lojistas reais cronometrados, sem ajuda.
