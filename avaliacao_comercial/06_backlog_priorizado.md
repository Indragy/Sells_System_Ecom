# Backlog priorizado

Impacto: 3 = destrava venda ou evita perda de dinheiro ou dado; 2 = alto; 1 = melhoria. O esforço está em dias (HIPÓTESE).

| # | Item | Impacto | Esforço | Depende de | Como validar |
|---|---|---|---|---|---|
| 1 | Tendência só com significância estatística | 3 | 1 d | — | backtest estável: Alfred ≤ média móvel |
| 2 | Sazonalidade anual com histórico longo (separar janela da série e checagem de 365 dias) | 3 | 1 d | — | backtest sazonal: viés < 10% |
| 3 | Evento comercial aplicado quando cai no horizonte da compra | 3 | 1–2 d | 2 | viés em novembro dentro de ±10% |
| 4 | Escolha de método por SKU pelo erro recente | 3 | 2 d | 1–3 | Alfred ≤ melhor baseline em todos os recortes |
| 5 | Prompt com resumo, não com a análise inteira | 3 | 1–2 d | — | < 30 mil tokens de entrada em 5.000 SKUs |
| 6 | Teto de IA por plano, reservado antes, global e em `/api/report` | 3 | 1 d | 5 | teste de 20 simultâneos |
| 7 | Deploy de preview e rollback | 3 | 1 d | — | URL, roteiro e rollback executado |
| 8 | Isolamento no Supabase de branch | 3 | 0,25 d | 7 | script com 0 falhas |
| 9 | Stripe em modo teste, fluxo completo | 3 | 1 d | 7 | roteiro com IDs de evento |
| 10 | Dados legais, DPO, operadores e DPAs | 3 | 1 d + jurídico | — | `/privacidade` sem pendência |
| 11 | Backtest em 1 a 3 lojas reais (modo local) | 3 | 1 d/loja | 1–4 | relatório em R$ com premissas |
| 12 | Resposta enxuta + upload por armazenamento + trabalho fora do loop | 2 | 3–4 d | 7 | 25 simultâneos, p95 < 60 s |
| 13 | Sentry, monitor externo, alerta de custo | 2 | 1 d | 7 | alerta disparado em teste |
| 14 | Chamadas reais + rodada 5 da prova | 2 | 0,5 d | chave | C6IA ok; custo real |
| 15 | Resumo dos top 10 no plano; jargão explicado; decimais em pt-BR; tirar avisos internos da seção "Atenção" | 2 | 1 d | — | 3 lojistas leem e explicam o plano |
| 16 | Integração de leitura UpSeller ou Bling (vendas, estoque, fornecedores) | 3 | 5–10 d | 7, 12 | ativação < 30 min medida |
| 17 | Exportar o pedido de compra aprovado ao ERP | 2 | 3–5 d | 16 | pedido aparece no ERP |
| 18 | Feedback do comprador ajustando o viés por SKU | 2 | 2–3 d | 4 | erro realizado cai mês a mês |
| 19 | Fila assíncrona para análises grandes | 2 | 3–5 d | 12 | 5.000 SKUs sem timeout |
| 20 | Teste grátis depois do diagnóstico; e-mail semanal | 1 | 2 d | 9 | conversão do teste medida |
