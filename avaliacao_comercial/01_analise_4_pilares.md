# Análise dos 4 pilares

Código avaliado: commit `68f317d`. "Medido" = rodado nesta avaliação (scripts e logs nesta pasta)
ou na auditoria de 06/12/2026 (`auditoria_100usuarios/`). Dados sempre fictícios.

| Pilar | Nota | Resumo em uma linha |
|---|---|---|
| 1.1 Aprendizado | **3/10** | Regras e estatística fixas; não aprende com o uso; previsão perde para média móvel em venda estável e sazonal |
| 1.2 Orquestração | **6/10** | Cálculo determinístico e IA só explica, com validador e degradação; mas sem fila, trava a instância e manda a análise inteira para a IA |
| 1.3 Memória | **5/10** | Memória por empresa isolada no código e cifrada onde é sensível; contexto da análise vai e volta pelo navegador e cresce com o tamanho da loja |
| 1.4 Conhecimento | **5/10** | Regras de reposição corretas (6/6 casos); base de conhecimento própria e sem revisor; taxas de canal vazias por padrão; fiscal sem validação de contador |

---

## 1.1 Aprendizado (learning machine) — 3/10

### O que cada componente é

| Componente | Tipo | Status | Evidência |
|---|---|---|---|
| Demanda base | Estatística (média aparada 5%) | FUNCIONA | `forecast.py:194-205` |
| Tendência | Regressão linear dos últimos 60 dias, limitada a ±50%, **sem teste de significância** | FUNCIONA, com defeito (abaixo) | `forecast.py:208-240` |
| Sazonalidade semanal | Estatística, **desligada na compra** ("a compra cobre semanas inteiras") | FUNCIONA (neutra na compra) | `forecast.py:707-712` |
| Sazonalidade anual | Estatística, **nunca entra na compra** (exige 365 dias, mas o histórico é cortado em 180) | FALHA DE DESENHO | `forecast.py:49`, `:713-715` |
| Datas comerciais (Black Friday, Natal...) | Fator calculado do histórico da categoria; aplicado **só com "hoje" dentro da janela do evento** | PARCIAL | `forecast.py:375-388`, fator aplicado logo depois (~`:730`) |
| Venda intermitente | Croston SBA | FUNCIONA | `forecast.py:456-500` |
| Estoque de segurança | Regra: z × σ × √LT por classe ABC; com pouco histórico, pico × LT máx − média × LT | FUNCIONA | `analysis.py:60-94` |
| Ponto de pedido / quantidade | Regra fixa | FUNCIONA | `analysis.py:467-515` |
| Escolha de fornecedor | Regra: custo total e prazo, com motivo de cada preterido | FUNCIONA | `analysis.py:315-458` |
| Priorização | Regra: urgência (crítico/atenção) e depois classe ABC | FUNCIONA | `analysis.py:517-547` |
| Texto ao lojista | LLM (só explica; números barrados pelo validador) | FUNCIONA com chave | `ai_report.py:451-612`, `validador_ia.py:257` |
| Aprendizado de máquina | — | **NÃO ENCONTRADO** | nenhum modelo treinado; nenhum parâmetro ajustado pelo erro |

**Conclusão:** não é uma *learning machine*. É um motor de regras e estatística clássica com um LLM redator. Isso não é defeito em si (é auditável e barato). O problema é que a estatística hoje **perde para o baseline mais simples** nos casos mais comuns.

### Backtest de previsão (medido)

`backtest_previsao.py`, log em `logs/backtest_previsao.json`. São 3 conjuntos fictícios de 2 anos. A previsão é refeita a cada 14 dias entre julho e dezembro de 2026, para os 30 dias seguintes. WAPE é o erro absoluto somado ÷ demanda real; viés é o erro com sinal ÷ demanda real.

| Conjunto / recorte | Alfred WAPE | Média móvel 28 d | Ano anterior | Alfred viés | Quem ganha |
|---|---|---|---|---|---|
| Estável (40 SKUs) | 8,1% | **4,3%** | 4,4% | −0,3% | baseline |
| Estável, classe A | 6,9% | **3,7%** | 4,1% | −0,3% | baseline |
| Estável, classe C | 11,9% | 6,0% | **5,9%** | −0,5% | baseline |
| Sazonal (40 SKUs) | 12,8% | 10,1% | **4,2%** | −5,5% | ano anterior |
| Sazonal, previsões de novembro (BF e Natal no horizonte) | 28,6% | 29,0% | **3,6%** | **−28,6%** | ano anterior |
| Intermitente puro (30 SKUs) | **50,0%** | 66,3% | 63,0% | +2,5% | **Alfred** |
| SKU novo (30 dias de histórico) | 11,8% | **6,0%** | — | −0,1% | baseline |

Causas confirmadas no código e em diagnóstico (`logs/` e saída do terminal):
1. **Tendência sobre ruído.** Num SKU de venda constante, o fator de tendência variou entre 0,95 e 1,12 entre previsões, sem mudança real (`forecast.py:208-240`, sem teste de significância). Isso aparece no plano real: "tendência de queda (0,84x)" reduziu a compra do SKU001 nos dados de exemplo (`logs/saidas/pequeno_plano_de_compras.md`).
2. **Sazonalidade anual inutilizada.** `dias_de_historico` é medido na série cortada em 180 dias (`forecast.py:49`, `:713`), então nunca chega a 365.
3. **Black Friday calculada mas não usada para comprar antes.** O fator foi calculado certo (3,04 contra 3,0 verdadeiro), mas só se aplica com "hoje" dentro da janela (`forecast.py:375`). Uma compra feita em novembro para a Black Friday sai com viés de −29% (falta de estoque no pico).

Ressalva honesta: o baseline "ano anterior" vence com folga nos dados sazonais porque eu gerei os dois anos com o mesmo padrão. Em loja real ele seria pior, mas a média móvel simples também venceu o Alfred, e ela não tem essa vantagem.

### Efeito de ruptura (medido, `logs/ruptura.txt`)

Demanda verdadeira de 10/dia em todos os casos:

| Caso | Alfred sem estoque | Alfred com estoque informado | Média 28 d |
|---|---|---|---|
| Ruptura atual (últimos 15 dias zerados, estoque 0) | 4,58 | **10,00** | 4,64 |
| Ruptura no meio (dias −60 a −40 zerados, estoque reposto) | 13,06 | **13,06 (+31%)** | 10,00 |
| Sem ruptura | 10,00 | 10,00 | 10,00 |

- A ruptura **atual** é corrigida quando o estoque é informado (a análise informa).
- A ruptura **passada e já resolvida** não é detectada (limite documentado em `backtest.py:20-25`: não há histórico de estoque nem de compras), e ainda **infla** a previsão via tendência.

### Ciclo de feedback

| Item | Status | Evidência |
|---|---|---|
| Decisão do comprador registrada (aceitou, ajustou, recusou, adiou) | FUNCIONA (com Supabase) | `decisoes.py:40`, `:121` |
| Previsto x realizado medido | FUNCIONA (painel de aprendizado) | `decisoes.py:270-357` (`erro_previsao_realizado`) |
| Feedback usado para mudar a próxima recomendação | **NÃO ENCONTRADO** | nenhum módulo de cálculo importa `decisoes`; só `rotas/historico.py` e `auth.py` |
| Backtest automático por cliente | PARCIAL | existe `/api/backtest-comparativo` (sob demanda, `rotas/analises.py:132`), não roda sozinho nem ajusta nada |
| Aprendizado entre clientes | NÃO ENCONTRADO | e é **desejável só agregado e anonimizado** (ex.: fatores de evento por categoria); com dado bruto seria vazamento |

### O que construir primeiro (por impacto)
1. **Previsão não pior que o baseline:** teste de significância na tendência (ou desligá-la abaixo de um R² mínimo); sazonalidade anual com histórico longo; evento aplicado quando cai **dentro do horizonte da compra**, não só "hoje". Validar com `backtest_previsao.py`: o Alfred tem de empatar ou vencer a média móvel em venda estável e vencer em novembro.
2. **Escolha de método por SKU pelo erro histórico:** backtest automático na própria análise, escolhendo entre Alfred, média móvel e ano anterior pelo menor WAPE recente. Isso é "aprender" de forma simples e auditável.
3. **Usar o feedback:** quando o comprador corrige sempre para cima num SKU ou categoria, ajustar o viés daquele SKU (limitado e explicado).

---

## 1.2 Orquestração do agente — 6/10

### Fluxo (lido no código)

```
Navegador ──POST /api/chat (planilhas + mensagem + análise assinada + modo + perfil)
  │                                   rotas/chat.py:57
  ├─ login + assinatura ativa ──────── rotas/comum.py:105 (tenant = id do token)
  ├─ análise anterior: confere assinatura HMAC por empresa ── contexto_assinado.py:63
  ├─ planilhas → ingest (validação, sinônimos, Full, trânsito) ── fontes/__init__.py, ingest.py
  ├─ cálculo determinístico ── analysis.analisar_skus (previsão, ES, PP, quantidade, fornecedor)
  ├─ payload (JSON da análise inteira) ── payload_analise.montar_payload
  ├─ teto diário de IA? ── cota_ia.excedeu (chat.py:225)
  ├─ IA (Claude): system + modo + perfil + RAG + <dados_nao_confiaveis>payload</...>
  │     └─ até 4 rodadas de ferramenta (ia_prompts.py:377); cada ferramenta = Python
  │        (ferramentas_modos.executar / _executar_ferramenta_chat); fora do modo = recusa
  ├─ validador: número/SKU que não está no cálculo → resposta descartada ── validador_ia.py:257
  ├─ falha da IA (429, timeout, 5xx) → resposta só com as contas + documentos ── ai_report.py:570-578
  └─ resposta + documentos markdown + análise assinada de volta ao navegador
```

### Verificações

| Item | Status | Evidência |
|---|---|---|
| Cálculo determinístico, IA só explica | FUNCIONA | número falso forçado na resposta da IA foi barrado (`auditoria_100usuarios/test_ataques.py::test_pi08`, passou) |
| Ferramentas | 16: 3 base de chat (`ia_prompts.py:270`, `:296`, `:346`) + 13 de modo (`ferramentas_modos.py:49-382`) | lidas |
| Ferramenta fora do modo | recusada com texto, não executa | `ai_report.py:597-598`; `test_pi06` passou |
| Parâmetro inválido | erro de entrada vira texto para a IA pedir o dado | `ferramentas_modos.py` (`ERROS_DE_ENTRADA`); teste `test_ferramenta_com_dado_errado...` |
| Loop | limite de 4 rodadas e mensagem de saída | `ia_prompts.py:377`, `ai_report.py:610-612` |
| Timeout e retry | timeout planejado pelo tempo restante + retentativas do SDK | `config_ia.py:40-48`, `ai_report.py:353-358` |
| 429 e queda da API | degrada sem erro 500 | `test_ia_fora_do_ar_429_ou_timeout_degrada_sem_500` passou |
| Prompt injection (código) | 11 casos passaram | `test_pi01`..`test_pi11` (auditoria). **Comportamento do modelo real: NÃO VERIFICADO** (sem chave) |
| Teto de 60 s | análise de 5.000 SKUs em 42 s sozinha; **25 simultâneos: p95 87 s** | `auditoria_100usuarios/RELATORIO.md` §3 |
| Fila assíncrona | **NÃO ENCONTRADO** | rota síncrona `async def` com trabalho bloqueante (`chat.py:57`, `:154`, `:218`) |
| Contexto enviado à IA | **análise inteira**: 68 mil caracteres (18 SKUs) até 20,2 milhões (5.000) | `ia_prompts.py:433-439`; medido |
| Rastro da decisão | PARCIAL: `rastreabilidade` por SKU na análise e `uso_ia` no log (modelo, tokens, custo, falha) | `payload` (`rastreabilidade`), `config_ia.py:64-77`. **Versão do prompt: NÃO ENCONTRADO** |
| Avaliação automática de qualidade (regressão de prompt) | PARCIAL: prova da Fase II (`eval/fase2`) com 255 pontos de IA nunca rodados | `eval/fase2/RELATORIO_FINAL.md` |
| Dependência do fornecedor de IA | modelo trocável por variável; **sem segundo provedor**; sem IA o produto ainda entrega as contas | `config_ia.py:16-20`; `docs/PLANO_DE_SAIDA.md` existe |

**Riscos:** instância travada por pedido; custo e janela de contexto explodem com o tamanho da loja; sem versão de prompt não dá para explicar uma recomendação antiga.

---

## 1.3 Memória — 5/10

| Tipo | Onde | Status | Evidência |
|---|---|---|---|
| Curto prazo (conversa) | no navegador; servidor aceita 12 mensagens de até 4.000 caracteres, só `user`/`assistant` | FUNCIONA | `ai_report.py:361-375` |
| Análise da conversa | volta ao navegador assinada (HMAC por empresa) e é reenviada a cada pergunta | FUNCIONA, mas **pesada**: 11 MB (3.000 SKUs) e 17,8 MB (5.000) | `contexto_assinado.py`; medido |
| Por cliente: parâmetros, perfil, fornecedores (contatos cifrados), cotação, rascunhos, tokens de integração (cifrados) | `dados_empresa` (Supabase) | FUNCIONA | `dados_empresa.py:24-47`, `cofre.py` |
| Histórico de pedidos e decisões | Supabase | FUNCIONA | `historico.py`, `decisoes.py` |
| Conhecimento (RAG) | 27 textos gerais + pasta por empresa | FUNCIONA | `rag.py:264-300` |
| Sistema (cache de login, assinatura, teto de IA, limites) | memória do processo + Redis opcional | FUNCIONA, mas por instância sem Redis | `auth.py:61`, `assinatura.py:38`, `cota_ia.py:17`, `protecao.py:56` |

- **Isolamento:**
  - Toda leitura e escrita filtra pelo `tenant_id` do token: 42 rotas protegidas e 47 ataques bloqueados (auditoria).
  - No Postgres real com os papéis do Supabase, `anon` e `authenticated` recebem "permission denied" nas 6 tabelas (`auditoria_100usuarios/logs/rls_postgres.txt`).
  - **No Supabase real: NÃO VERIFICADO.**
  - O RLS nega o acesso dos papéis públicos, mas não separa empresa de empresa: o isolamento depende só do código.
- **Qualidade:**
  - Não há expiração de memória, salvo os rascunhos (limite de 200) e o histórico de fornecedores (limite de 200).
  - O usuário corrige editando ou excluindo.
  - Não há detecção de parâmetro velho; por exemplo, taxa de canal sem data de atualização (`parametros_financeiros.py`).
- **Custo:** o contexto que vai à IA **não cresce com o tempo de uso** (histórico limitado a 12 mensagens), mas **cresce linearmente com o número de SKUs** (~3,8 mil caracteres por SKU).
- **Sem Supabase:** grava em arquivo local (`dados_empresa.py:18-47`). Em produção a subida é recusada sem `SUPABASE_SERVICE_ROLE_KEY` (`api/index.py:84-105`), então o arquivo local nunca vira armazenamento de produção. **Aceitável.**
- **LGPD:** exportar e excluir cobrem as 6 tabelas, incluindo `dados_empresa` (`conta.py:28-35`). Logs da Vercel e faturas do Stripe ficam fora.

---

## 1.4 Conhecimento e dados do tema — 5/10

| Item | Status | Evidência |
|---|---|---|
| Base de conhecimento (RAG) | 27 textos **próprios**, versionados, com validade de 1 ano; **nenhum com revisor** | `knowledge/*.md` (cabeçalho `fonte: texto próprio do Alfred`, `data: 2026-11-11`); 0 arquivos com campo de revisão |
| Calendário comercial | 7 eventos com regra de data; fator vem do histórico, nunca inventado | `data/calendario_comercial.json` |
| Taxas por canal | **vazias por padrão**; o usuário preenche; o Alfred avisa a lacuna | `data/parametros_financeiros.json:2` |
| Versão e data das taxas | NÃO ENCONTRADO (sem data de atualização por campo) | `parametros_financeiros.py:18-26` |
| Fiscal (ICMS-ST) | calcula com alíquotas informadas e diz "confirme com o contador"; **sem validação de contador e sem o rótulo "não é parecer fiscal"** | `nucleo_financeiro.py:336-343` |

### Conferência independente da lente C (medido)

`conferencia_compras.py` (regra de reposição, 6 casos) e `auditoria_100usuarios/calculo_independente.py` (previsão + regra, 4 casos):

| Caso | Independente | Alfred | Bate? |
|---|---|---|---|
| Simples (10/dia, LT 10, estoque 50) | PP 100, Q 250 | PP 100, Q 250 | sim |
| Pedido mínimo 400 | Q 400 | Q 400 | sim |
| Caixa de 12 | Q 252 | Q 252 | sim |
| Em trânsito 80 (posição 130 > PP) | Q 0 | Q 0 | sim |
| Lead time 45 dias (5/dia) | PP 225, Q 125 | PP 225, Q 125 | sim |
| Estoque folgado (40 dias) | Q 0 | Q 0 | sim |
| Cobertura (todos os casos) | posição ÷ demanda | igual | sim |
| Lote econômico (3.650/ano, R$ 150, R$ 10) | 331 | 331 | sim (prova Fase II) |
| Intermitente (Croston) | média 2,0/dia, Q 62 | 1,9/dia, Q 62 | sim |
| SKU sem venda | Q 0 | Q 0 | sim |
| **Pouco histórico (7 dias de 4/dia)** | ES 0, PP 28, Q 110 | ES 4, PP 28,4, **Q 99** | **não (−10%)**, causa NÃO VERIFICADA |

**Divergência material:**
- **A regra de compra está certa.** O erro está na **previsão**, que vem antes dela: tendência sobre ruído, ano anterior não usado, evento não antecipado.
- Full (estoque no CD do marketplace) tem testes próprios no repositório (`tests/test_full_por_canal.py`), mas não refiz a conta de forma independente.

### Qualidade da explicação ao lojista (5 saídas reais, sem IA)

Arquivos em `logs/saidas/`:

| Saída | Avaliação |
|---|---|
| Resposta do chat, 18 SKUs | Clara no essencial (2 críticos, 4 em excesso, 32,6% do faturamento). Depois, um parágrafo técnico: "estoque de segurança calculado por fallback de pico de demanda fica MENOS conservador" |
| Plano de compras, 18 SKUs | Bom: tabela com o quê, quanto, de quem, custo, urgência e porquê. Ruins: "lead time" e "tendência (0,84x)" sem explicação; decimais misturados ("7.0 dia(s)", "32.6%" ao lado de "R$ 16.940,00"); a seção "Previsão — Atenção" lista 10 avisos internos ("efeito do dia da semana não aplicado") como se fossem problemas |
| Análise de estoque, 18 SKUs | Clara (cobertura, data de ruptura, classificação) |
| Resposta do chat, 500 SKUs | Clara ("106 críticos, 50 em excesso") |
| Plano de compras, 500 SKUs | **Inutilizável para leitura:** 299 KB e 709 linhas de tabela, sem resumo dos 10 mais importantes no topo |

Com a IA ligada, o texto é reescrito pelo modelo: **NÃO VERIFICADO** (sem chave).

### O que falta de conhecimento do setor
- Sazonalidade por segmento (moda, eletrônicos, casa) como valor inicial para SKU sem histórico.
- Devolução por categoria (hoje é um parâmetro único por canal).
- Promoções e kits (componente de kit consumindo estoque).
- Produtos substitutos (ruptura de um aumenta a venda do outro).
- Prazo do fornecedor variável (só há o máximo, opcional).
- Importação com câmbio e prazo de desembaraço.
- Taxas de canal mantidas e datadas.
