# Relatório final: Alfred pronto para vender? (15/12/2026)

**Resposta: ainda não.** O código está pronto para o piloto; falta o ambiente real e os dados legais. O produto segue **INAPTO** (nota 37/100, antes 33).

- **Portões que passaram (2 de 15):** G4, custo de IA, no ambiente substituto; G9, previsão, em dados sintéticos.
- **O que falta não é código:**
  - ambiente de teste (G1, G2, G3);
  - CNPJ, DPO e DPAs (G8);
  - lojas reais (G11).
- **Detalhe:** `00_VEREDITO.md` e `02_portoes_aptidao.md`.

## Feito (branch `feat/alfred-pronto`, um commit por item)

| Item | Resultado |
|---|---|
| 0 Correções iniciais | concluído |
| 2 Isolamento | RLS por `app_metadata`, 73 ataques no CI; falta a branch do Supabase |
| 3 Orçamento de IA | teto de 20% do preço, reserva atômica, disjuntor global, falha fechada |
| 4 Cobrança | plano pelo webhook, inadimplência, reconciliação |
| 5 Roteador | código pronto; aceite com o modelo real pendente |
| 6 Fila de análises | backend e tela (navegador testado) |
| 7 Banco | consultas em SQL e lote, equivalência conferida |
| 8 Segurança | 73 ataques, auditoria só inserção |
| 9 Alertas | 5 alertas testados com Sentry falso |
| 10 Previsão | Alfred ≤ melhor baseline nos 3 conjuntos; viés de novembro +0,6% |
| 11 Carga | 3.000 contas, 0 erro 5xx, análise p95 33 s; chat com loja grande p95 8 a 11 s nesta máquina |
| G8 (código) | exclusão ao cancelar, retenção de 1 a 12 meses, `/privacidade` com 6 operadores |
| 12 | portões e veredito atualizados; varredura de segredos sem segredo real |

**Suíte:** 883 testes passam, cobertura de 90,42%. Ataques: 73 passam. Ruff limpo.

## Critérios que não passaram ou não foram verificados

- **Chat com contexto de 1.000 SKUs e 30 conversas simultâneas:** p95 de 8 a 11 s, contra a meta de ≤ 3 s, numa máquina de 4 núcleos. O servidor gasta 0,1 a 0,7 s por mensagem; o resto é fila. Na Vercel, a escala e o tempo da Anthropic até o 1º token **não foram verificados**.
- **Custo por mensagem:** −29% contra a estimativa, fora de ±20%. A estimativa supunha 1,5 chamada por mensagem e foi medida 1. O divisor de tokens (3,5) continua hipótese.
- **Com o modelo real, não rodaram:** aceite do roteador, 20 frases de injeção e custo real. Falta a chave de teste.

## Achados que mudam decisão

1. **Disjuntor global:** o padrão de US$ 30/dia corta a IA a partir de ~1.100 mensagens por dia somando todas as contas. Com 3.000 contas ele abriu, como deve. O valor de produção é decisão do fundador.
2. **Preço do Essencial divergente:** R$ 97 nos documentos e R$ 147 no código. Isso muda o teto de IA da conta.
3. **Exclusão de conta deixava dados:** a fila de análises e as planilhas no Storage ficavam para trás. Corrigido.
4. **Agendamentos:** nenhuma rota agendada rodava (não havia agenda em `vercel.json`). Agora estão as 4.

## Próximos passos (24 a 72 h, do fundador)

1. Criar o ambiente de teste: branch do Supabase (tem custo), Upstash, Stripe em modo teste, chave de teste da Anthropic e preview na Vercel. `PENDENCIAS_HUMANAS.md` §1 e §2.
2. Preencher `ALFRED_EMPRESA_*` e `ALFRED_DPO_*` e aceitar os DPAs (G8).
3. Rodar os roteiros já prontos no preview: ataques, Stripe, aceite do roteador e carga (§4).
4. Escolher 1 a 3 lojas para o piloto (G11).
