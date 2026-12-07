# O que não consegui verificar e o que preciso

| Item | Por quê | O que você precisa fornecer |
|---|---|---|
| 3 a 5 chamadas reais à IA (custo, latência, qualidade do texto, prompt injection no modelo) | Sem `ANTHROPIC_API_KEY` neste ambiente; o formulário seguro não aceita chave da Anthropic | Chave de teste com limite de gasto na variável `ANTHROPIC_API_KEY`, numa sessão nova; revogar depois |
| Deploy, concorrência real por instância, limites de 4,5 MB e 60 s na Vercel | Sem projeto Vercel | Projeto de preview e permissão para deploy de preview |
| Isolamento e RLS no Supabase real | Sem projeto | Branch do Supabase (URL, chave anon, service role) |
| Stripe: teste grátis, upgrade, cancelamento, falha de pagamento | Sem conta de teste | Chaves de modo teste e o segredo do webhook |
| Taxa do Stripe Brasil | Página oficial não confirmada (só fontes de terceiros) | Conferir em stripe.com/br/pricing ou no painel |
| Valor real em lojas (G11) | Nenhum dado real | 1 a 3 lojas com autorização por escrito; exportações de 6 a 12 meses de vendas, estoque e fornecedores; eu rodo o backtest em modo local e anonimizo |
| Ativação em menos de 30 min (G10) | Precisa de pessoa real | 3 lojistas dispostos a fazer o fluxo cronometrado |
| Preço e CAC | Nenhuma conversa de venda feita | Resultado das 5 a 10 conversas de `docs/OFERTAS.md` |
| Concorrentes: preço e qualidade da sugestão de compra do UpSeller, Bling e Magiic | Só material dos próprios fornecedores; sem preço público confirmado | Conta de teste do UpSeller ou Bling para comparar a sugestão deles com a do Alfred na mesma loja |
| Causa da divergência no caso de pouco histórico (Q 99 contra 110) | Não rastreei até o fim | Nada; é investigação de código (item 3 do plano) |
| Conferência independente do estoque no Full | Não refeita (só os testes do repositório) | Nada; posso fazer na próxima rodada |
| Revisão da base de conhecimento por especialista e do ICMS-ST por contador | Exige pessoa qualificada | Contador ou especialista em compras para revisar `knowledge/` e `difal-icms-st.md` |
