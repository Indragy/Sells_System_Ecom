# Prompt para o comitê: CTO, CEO e Gerente financeiro

Use este mesmo prompt nos três skills:
`/cto-saas-automacoes:cto-saas-automacoes`, `/ceo-saas-startup:ceo-saas-startup` e `/gerente-financeiro-compras:gerente-financeiro-compras`.
Cada um responde **todas** as perguntas da seção 3, com profundidade maior na sua parte da seção 4.

---

## 1. Contexto

O Alfred é um agente de IA para **e-commerces iniciantes**: lojistas que estão começando e aprendendo o mercado. Ele lê planilhas de vendas e estoque, sugere compras e reposição, calcula custo de importação, conversa por chat e guarda regras de cada loja.

A avaliação comercial de 07/12/2026 deu **INAPTO, nota 33/100**: 0 de 15 portões passaram e 7 bloqueantes seguem abertos (G1 isolamento no banco real, G2 deploy com rollback, G3 Stripe real, G4 custo de IA, G8 LGPD, G9 previsão, G11 lojas reais). Em 09/12 entraram o prompt só com resumo e o teto de IA por plano, ainda sem reavaliação.

Leia antes de responder (repositório `Sells_System_Ecom`):

- `avaliacao_comercial/00_VEREDITO.md` até `07_nao_verificado.md`
- `avaliacao_comercial/03_unit_economics.csv` e `03_premissas.csv`
- `avaliacao_comercial/visual/LEIA-ME.md`, `visual/dados/*.csv` e `visual/graficos/LEGENDAS.md`
- `auditoria_100usuarios/RELATORIO.md`. O teste de carga local mostrou p95 de 62,5 s com 10 usuários simultâneos numa instância e 627 s com 100 usuários (IA simulada).

## 2. Público-alvo (patentes)

Faixas de **faturamento mensal** informadas pelo fundador. Se a fonte que você encontrar usar faturamento anual, converta e diga isso.

| Patente | Grupo | Faturamento | Perfil |
|---|---|---|---|
| Soldado de e-commerce | Praça | R$ 2 mil a 5 mil | primeiras vendas |
| Cabo do e-commerce | Praça | R$ 10 mil a 20 mil | gestão financeira excelente, economiza imposto |
| 3º Sargento de armazém | Praça | R$ 30 mil a 60 mil | |
| 2º Sargento de marketplace | Praça | R$ 70 mil a 100 mil | |
| 1º Sargento de e-commerce | Praça | R$ 100 mil a 200 mil | |
| Tenente | Oficial | R$ 500 mil a mais de 1 milhão | |
| Capitão | Oficial | R$ 1 milhão a 5 milhões | |
| Coronel | Oficial | R$ 5 milhões a 15 milhões | |

Há lacunas entre as faixas (5 a 10 mil, 20 a 30 mil, 60 a 70 mil, 200 a 500 mil). Aponte as lacunas e proponha como tratá-las, sem mudar a régua por conta própria.

## 3. Perguntas que os três devem responder

1. **Margens de lucro por patente.** Margem bruta, margem de contribuição e margem líquida em %, pesquisadas na internet. Inclua:
   - taxas de marketplace (Mercado Livre, Shopee, Amazon, Magalu) e de gateway;
   - frete, devolução e mídia paga;
   - imposto (Simples Nacional, Anexo I, por faixa de receita bruta anual; mostre a alíquota efetiva).
   Mostre a conta.
2. **Pesquisa de mercado.**
   - Tamanho do e-commerce brasileiro e número de lojas por faixa de faturamento.
   - Quantos lojistas existem em cada patente. Se não houver dado direto, faça uma estimativa marcada como HIPÓTESE e mostre o método.
   - Concorrentes do Alfred (ERPs com sugestão de compra, ferramentas de BI e IA para lojista) e seus preços.
   - Quanto cada patente paga hoje em ferramentas.
3. **Plano para atualizar o Alfred o mais rápido possível.**
   - Ordem de ataque dos 7 bloqueantes e o que dá para fazer em paralelo.
   - Prazo em dias de trabalho de 1 pessoa.
   - Critério de pronto de cada item.
4. **Robustez do servidor.**
   - Que infraestrutura o Alfred precisa para 100, 1.000, 3.000, 10.000 e 50.000 contas, com a mistura de patentes que você assumir: CPU e memória por função, tempo máximo, fila assíncrona, quantas análises simultâneas.
   - Preço mensal real de cada opção (Vercel, Supabase, Redis, provedor de IA), com link e data.
5. **Banco de dados mais rápido.** O que configurar no Supabase/Postgres e quanto ganha cada item:
   - índices nas consultas reais do código;
   - pool de conexões (Supavisor, modo transaction);
   - custo do RLS e como reduzi-lo;
   - particionar o histórico;
   - cache no Redis;
   - réplica de leitura;
   - tamanho de compute.
   Indique onde medir antes e depois.
6. **Oferta por patente.**
   - Que plano do Alfred serve a cada patente e quanto cobrar, como fração do valor gerado (estoque parado liberado, ruptura evitada, horas poupadas).
   - Se o Alfred deve atender Oficiais agora ou só Praças.

## 4. Foco de cada um

- **CTO (cto-saas-automacoes):** perguntas 3, 4 e 5 em profundidade. Leia o código (`src/`, `api/`, `vercel.json`, migrações do Supabase) e cite arquivo e linha. Dimensione a infraestrutura com o teste de carga existente. Proponha a fila (por exemplo Vercel Queues ou Workflows) e as mudanças de banco em ordem de ganho por esforço.
- **CEO (ceo-saas-startup):** perguntas 2 e 6 em profundidade. Indique qual patente atacar primeiro e por quê, o canal de aquisição de cada uma e o posicionamento contra os ERPs.
- **Gerente financeiro (gerente-financeiro-compras):** perguntas 1 e 6 em profundidade. Monte a tabela de margens por patente, o unit economics do Alfred por plano, o ponto de equilíbrio e o caixa dos próximos 6 meses. Valide as contas de estoque do Alfred contra a prática (cobertura, ponto de pedido, curva ABC).

## 5. Regras

- **Dado real com fonte.** Todo número de mercado leva link, nome da fonte e data da consulta. Separe DADO (medido ou publicado) de HIPÓTESE (premissa sua). Nunca invente taxa, preço ou resultado de cliente.
- Prefira fontes primárias: ABComm, Neotrust/Confi, Sebrae, IBGE, Receita Federal (Simples Nacional), as páginas oficiais de tarifas dos marketplaces e as páginas de preço da Vercel, Supabase, Upstash e Anthropic.
- Não altere o código do produto, não faça deploy, não use chaves nem dados reais de loja. Se encontrar segredo, informe só o caminho do arquivo.
- Se algo não puder ser verificado, escreva "não verificado" e diga como verificar.
- Termine com os próximos passos de 24 a 72 horas.

## 6. Entrega

Grave um arquivo em `avaliacao_comercial/plano_agentes/`:

- CTO: `cto_plano_tecnico.md`
- CEO: `ceo_mercado_e_oferta.md`
- Gerente financeiro: `financeiro_margens_e_unit_economics.md`, mais `margens_por_patente.csv` com as colunas `patente, faturamento_min, faturamento_max, margem_bruta_pct, margem_contribuicao_pct, margem_liquida_pct, origem, fonte`.

Depois os três são consolidados em `plano_integrado.md`: as respostas às 6 perguntas, as divergências entre eles e uma decisão.
