# Plano para ficar apto

Objetivo intermediário: **APTO PARA PILOTO CONTROLADO** (até 10 contas). Para isso, G1, G3, G4, G8 e G9 precisam passar. Depois vêm os demais portões. O esforço é de 1 pessoa (com Claude Code) e está em dias úteis (HIPÓTESE).

## Ordem (primeiro o que protege dinheiro, dado e confiança)

| # | Item | Portão | Esforço | Como validar (critério objetivo) |
|---|---|---|---|---|
| 1 | Previsão sem defeito: tendência só se significativa; sazonalidade anual com histórico longo; evento aplicado quando cai no horizonte da compra | G9 | 3–4 d | `backtest_previsao.py`: Alfred ≤ média móvel em estável e sazonal; viés em novembro dentro de ±10% |
| 2 | Escolha de método por SKU pelo menor erro recente (Alfred, média móvel ou ano anterior), com o método mostrado ao usuário | G9 | 2 d | backtest: Alfred ≤ melhor baseline em todos os recortes |
| 3 | Investigar a divergência do caso de pouco histórico (Q 99 contra 110) e documentar a regra | G9 | 0,5 d | `auditoria_100usuarios/calculo_independente.py` sem divergência sem explicação |
| 4 | Prompt só com um resumo (top N SKUs por urgência e valor, totais); detalhe via ferramenta | G4, G5 | 1–2 d | log `uso_ia`: menos de 30 mil tokens de entrada para 500 e 5.000 SKUs |
| 5 | Teto de IA por plano, reservado **antes** da chamada (Redis), teto global diário e `/api/report` com teto (ou desligado) | G4 | 1 d | 20 pedidos simultâneos da mesma conta: o gasto não passa do teto; teto global testado |
| 6 | Deploy de preview idêntico à produção (Vercel + Supabase de branch + Redis + Stripe em modo teste) e rollback documentado (promover o deploy anterior) | G2 | 1 d | URL de preview; login, upload, resposta, webhook de teste; rollback executado 1 vez |
| 7 | Rodar `eval/fase2/isolamento_supabase.py` na branch | G1 | 2 h | 0 falhas |
| 8 | Stripe em modo teste: teste grátis, upgrade, cancelamento, cartão recusado, webhook reenviado | G3 | 1 d | roteiro com prints/IDs de evento; acesso bloqueado na inadimplência |
| 9 | Dados legais e DPO preenchidos; lista de operadores (Vercel, Supabase, Stripe, Anthropic, Upstash) e transferência internacional na política; contrato/DPA de cada um aceito | G8 | 1 d + jurídico | `/privacidade` sem "pendente"; DPAs arquivados |
| 10 | Resposta enxuta + upload por armazenamento (Blob/Storage) para caber nos 4,5 MB; tirar o trabalho pesado do loop (`def` ou thread) | G5 | 3–4 d | `carga.py` contra o preview: 25 simultâneos com p95 < 60 s, sem erro |
| 11 | Sentry + monitor externo do health; health checando banco e Redis; alerta de custo de IA por conta | G7 | 0,5–1 d | derrubar o Redis no preview gera alerta em menos de 5 min |
| 12 | 3 chamadas reais com chave de teste + rodada 5 da prova (`eval/fase2`) | G6 | 0,5 d + avaliador | C6IA sem falha; custo e latência reais registrados |
| 13 | Backtest em 1 a 3 lojas reais autorizadas (dados anonimizados), em modo local | G11 | 1 d por loja | relatório por loja: ruptura e excesso em R$, com premissas |
| 14 | Teto e preço por plano refeitos com o custo real medido no item 12 | G12, G13 | 0,5 d | `unit_economics.py`: margem ≥ 60% no uso médio e > 0 no pior caso, nos dois planos |

**Total:** cerca de 17 a 21 dias de trabalho, mais o jurídico e o tempo das lojas.

- **Itens 1 a 9:** levam ao piloto controlado (cerca de 10 a 12 dias).
- **Itens 10 a 14:** levam a "apto para comercializar".
- **G14, defensabilidade, depende de produto, não de correção:** ver o degrau 1 em `05_plano_escala_100_1000_3000.md` (integração com UpSeller ou Bling, e a rotina de compra dentro do Alfred).
