# Briefing de Frontend — Alfred (Agente de Compras)

> Este arquivo é para ser colado/anexado em outra IA (ex.: ChatGPT) para que ela
> desenhe e implemente um novo frontend para este produto. Ele descreve tudo
> que uma pessoa/IA precisa saber para entregar uma interface completa, sem
> precisar acessar o restante do repositório: o que o produto é, o contrato
> exato de API (requests/responses), o formato dos dados que a tela precisa
> renderizar, as regras de negócio que a UI tem que respeitar, o que já existe
> hoje (ponto de partida) e o que pode ser livremente redesenhado.

---

## 1. O que é o produto

**Alfred** é um agente de IA para o setor de compras de um e-commerce que vende
no Mercado Livre e na Shopee, com estoque compartilhado entre os dois canais e
múltiplos fornecedores por SKU. Ele analisa vendas, estoque e fornecedores e
recomenda o que comprar, quanto comprar e de qual fornecedor.

**Regra inegociável do produto (isso é sobre o PRODUTO, não sobre o backend —
a UI também precisa respeitar isso no tom/copy): o sistema nunca compra
automaticamente.** Ele só recomenda; a decisão final é sempre de uma pessoa.
Nunca desenhe um botão como "Comprar", "Confirmar pedido" ou qualquer CTA que
sugira que uma compra real será executada pela ferramenta.

A interface é um **chat web** (o usuário conversa com o Alfred em linguagem
natural), não um dashboard de formulários. O usuário anexa até 3 planilhas
(vendas, estoque, fornecedores) e pede análises; o Alfred responde em texto e,
quando fizer sentido, entrega 3 documentos (relatórios) para abrir ou baixar.

---

## 2. O que NÃO muda (o backend é fixo — só o frontend está em jogo)

- Backend: Python (FastAPI), rodando como função serverless única no Vercel.
- **Todo cálculo numérico é feito em Python, nunca no frontend nem pela IA.**
  O frontend só exibe números que já vêm prontos da API — nunca deve
  recalcular, arredondar ou re-derivar nenhum valor financeiro/estoque.
- O contrato de API abaixo (seção 4) é a única coisa com que o novo frontend
  pode conversar. Não crie endpoints novos nem assuma campos que não estão
  documentados aqui.
- Upload de arquivo é sempre `.csv`, no máximo 3 arquivos por vez, 2MB cada.

---

## 3. Identidade visual atual (ponto de partida, não é camisa de força)

O frontend atual é um HTML/CSS/JS puro (sem framework), com:

- **Nome/marca:** Alfred. Tom: profissional, mas com um toque de personalidade
  (referência ao mordomo do Batman — alguém que assessora e alerta, mas nunca
  age no lugar do "herói"/dono do negócio).
- **Paleta atual** (você tem liberdade total para propor uma nova):
  - Claro: fundo `#f5f4f1`, painel `#ffffff`, texto `#24211d`, accent laranja
    `#c2621f` → `#e2933f` (gradiente).
  - Escuro: fundo `#14130f`, painel `#211f1c`, texto `#ece8e1`, accent
    `#e08a4c` → `#ffb676`.
  - Cores de status (usadas em badges de urgência e saúde financeira — ver
    seção 5): vermelho para Crítico, amarelo para Atenção, verde para OK/
    Saudável, azul para Excesso, cinza para Sem Giro.
- **Fonte:** Inter (Google Fonts).
- **Toggle de tema claro/escuro manual**, persistido no navegador (localStorage),
  aplicado antes da primeira pintura da página (sem flash).
- **Layout:** cabeçalho fixo (logo + nome + badge de status + toggle de tema +
  botão de configurações) → área de chat rolável (mensagens em bolhas,
  usuário à direita, Alfred à esquerda) → composer fixo embaixo (textarea +
  botão de anexar + botão de enviar).
- Micro-animações: mensagens entram com fade+slide, botões reagem a hover,
  fundo com blobs coloridos borrados em movimento lento (sutil, mas
  perceptível), indicador de "digitando" animado.

**Você tem liberdade criativa total para redesenhar isso do zero** — cores,
tipografia, layout, framework, animações. O que não pode mudar é o *contrato
de dados* (seção 4-5) e as *regras de negócio/copy* (seção 6-7).

---

## 4. Contrato de API (completo)

Base: mesma origem (o backend serve tanto a página quanto a API). Todos os
endpoints aceitam um header opcional `X-Access-Code` (só é obrigatório se o
backend tiver sido configurado com um código de acesso — trate como opcional
por padrão, mas dê suporte a configurá-lo, ver seção 6).

### `GET /api/health`
Healthcheck. Resposta:
```json
{ "status": "ok" }
```

### `POST /api/chat`
O endpoint principal. **multipart/form-data**:

| Campo | Tipo | Obrigatório | Descrição |
| --- | --- | --- | --- |
| `message` | string | Não | Texto da mensagem do usuário (pode ser vazio se só está anexando arquivos) |
| `files` | até 3 arquivos `.csv` | Não | As planilhas. São identificadas pelo **nome do arquivo**, não pela ordem: o nome precisa conter "venda", "estoque" ou "fornecedor" (case-insensitive) |
| `history` | string (JSON) | Sim | Histórico da conversa no formato `[{"role":"user"|"assistant","content":"..."}]`. Enviar `"[]"` na primeira mensagem |
| `analysis_context` | string (JSON) | Sim | O payload de análise da mensagem anterior (para perguntas de acompanhamento sem reenviar as planilhas). Enviar `"null"` se ainda não há nenhuma análise |

**Resposta (200):**
```json
{
  "reply": "texto em markdown que o Alfred respondeu",
  "documents": [
    { "name": "analise_vendas.md", "content": "# Análise de Vendas...(markdown completo)" },
    { "name": "analise_estoque.md", "content": "..." },
    { "name": "plano_de_compras.md", "content": "..." }
  ],
  "analysis_context": { "...o payload completo, ver seção 5..." },
  "modo": "anthropic" | "mock"
}
```
- `documents` vem **vazio** (`[]`) na maioria das respostas — só vem preenchido
  quando o usuário pediu explicitamente uma análise/relatório completo (a
  geração de documento é sob demanda, nunca automática a cada mensagem).
  Quando vier, cada item é o **conteúdo em markdown puro** de um relatório —
  cabe ao frontend renderizar isso (ex.: com uma lib de markdown→HTML) e
  oferecer "abrir em nova aba" / "baixar como .html".
- `analysis_context`: guarde esse objeto inteiro no estado do frontend (ex.:
  React state) e reenvie-o em `analysis_context` na próxima chamada — é assim
  que o Alfred "lembra" da última análise sem precisar reenviar os CSVs.
- `modo`: mostre isso na UI (ex.: um badge "IA ativa" vs. "Modo mock") — em
  modo mock (sem chave de IA configurada no servidor) as respostas são mais
  limitadas (documentos ainda funcionam, mas não há conversa livre).

**Erros:**
- `400` — planilha com problema de formato, arquivo não é `.csv`, mais de 3
  arquivos, ou arquivo grande demais. `detail` explica o problema.
- `401` — código de acesso ausente/inválido (`X-Access-Code`).
- `502` — falha ao chamar a IA (chave inválida, rate limit etc.). Corpo:
  `{"erro": "mensagem"}` (chave diferente de `detail`, cuidado).

**Casos especiais que a UI precisa tratar bem (já testados no backend):**
- Enviar só 1 ou 2 das 3 planilhas → resposta 200 normal, mas `reply` explica
  o que falta (ex.: "Ainda faltou: estoque, fornecedores"). Não é erro HTTP.
- Enviar só uma mensagem de texto, sem nenhuma planilha, e sem análise prévia
  na conversa → o Alfred pede as 3 planilhas.
- Enviar só uma mensagem de texto, sem planilha, mas já havendo uma análise
  anterior na conversa (contexto enviado) → funciona como pergunta de
  acompanhamento sobre os dados já analisados.

### `GET /api/report`
Endpoint legado — gera um relatório único a partir dos CSVs fixos em `/data`
do servidor (não usa upload). Resposta:
```json
{ "markdown": "...", "data_referencia": "2026-09-26", "modo": "anthropic" | "mock" }
```
Provavelmente não é necessário para o novo frontend (é resquício da versão
CLI), mas documentado por completude.

### `GET /api/historico`
Lista os períodos disponíveis para consulta de histórico. Resposta:
```json
{
  "periodos_disponiveis": [
    "ultimos_7_dias", "ultimos_30_dias", "ultimos_90_dias", "ultimos_180_dias", "ultimos_365_dias",
    "semana_atual", "semana_anterior", "mes_atual", "mes_anterior",
    "trimestre_atual", "trimestre_anterior", "semestre_atual", "semestre_anterior",
    "ano_atual", "ano_anterior"
  ]
}
```

### `GET /api/historico/{periodo}`
Métricas agregadas de um período (ex.: `/api/historico/mes_atual`). Ver schema
completo na seção 5. **Erros:** `404` período desconhecido ou sem nenhum
histórico ainda; `501` histórico não configurado no servidor (recurso
opcional — a UI deve tratar isso graciosamente, ex.: escondendo a seção de
histórico ou mostrando "recurso não disponível", nunca uma tela de erro crua).

---

## 5. Schema de dados

### 5.1. `analysis_context` (o payload de análise — o "coração" da UI)

```json
{
  "data_referencia": "2026-09-17",
  "total_skus_analisados": 18,
  "skus": [
    {
      "sku": "SKU001",
      "produto": "Fone de Ouvido Bluetooth TWS",
      "estoque_atual": 72,
      "estoque_minimo": 72,
      "velocidade_7d_total": 10.0,
      "velocidade_14d_total": 10.64,
      "velocidade_30d_total": 10.27,
      "velocidade_referencia": 10.25,
      "cobertura_dias": 7.03,
      "data_estimada_ruptura": "2026-09-24",
      "fornecedor_recomendado": "Fornecedor Alfa Eletrônicos",
      "lead_time_dias": 20,
      "custo_unitario": 55.0,
      "quantidade_minima_pedido": 100,
      "ponto_pedido": 276.92,
      "quantidade_sugerida": 308,
      "custo_estimado_compra": 16940.0,
      "dias_cobertura_compra_sugerida": 30.06,
      "custo_mensalizado_compra": 16906.21,
      "urgencia": "Crítico",
      "preco_venda_medio": 89.77,
      "margem_estimada": 34.77,
      "margem_percentual": 0.387,
      "n_fornecedores": 1,
      "tem_multiplos_fornecedores": false,
      "comparativo_fornecedores": [
        {
          "fornecedor": "Fornecedor Delta Cabos & Cia",
          "lead_time_dias": 25,
          "quantidade_minima_pedido": 500,
          "custo_unitario": 5.2,
          "ativo": true,
          "margem_estimada": 14.77,
          "margem_percentual": 0.74
        }
      ]
    }
  ],
  "financeiro": {
    "dias_periodo_analisado": 60,
    "faturamento_total_periodo": 281252.97,
    "faturamento_diario_medio": 4687.55,
    "horizonte_projecao_dias": 30,
    "faturamento_projetado_horizonte": 140626.49,
    "custo_total_compras_sugeridas": 47220.0,
    "custo_mensalizado_compras_sugeridas": 47131.61,
    "saldo_projetado_apos_compras": 93494.87,
    "percentual_faturamento_comprometido": 33.52,
    "classificacao_saude_compra": "saudavel"
  }
}
```

**Campos importantes para a UI saber interpretar:**

- `urgencia` — string, um dos 5 valores exatos: `"Crítico"`, `"Atenção"`,
  `"OK"`, `"Excesso"`, `"Sem Giro"`. Use cores/badges consistentes (crítico =
  vermelho/alarme; atenção = amarelo; OK = neutro/verde claro; excesso = azul
  "capital parado"; sem giro = cinza "sem movimento"). **Nunca traduza,
  abrevie ou invente uma 6ª categoria** — são exatamente essas 5 strings.
- `quantidade_sugerida` — quando é `0`, significa "nenhuma ação necessária
  agora" (não é um erro nem um dado faltando).
- `comparativo_fornecedores` — só existe (array) quando `tem_multiplos_fornecedores`
  é `true`. Quando existir, vale a pena mostrar uma tabela/expansível
  comparando os fornecedores por custo/lead time/margem.
- `dias_cobertura_compra_sugerida` e `custo_mensalizado_compra` podem vir
  `null` quando não há velocidade de venda suficiente para calcular — trate
  como "não aplicável", nunca como zero.
- `financeiro.classificacao_saude_compra` — um de 4 valores exatos:
  `"saudavel"`, `"atencao"`, `"critico"`, `"sem_referencia"`. Essa é
  provavelmente a métrica mais importante para destacar com destaque visual
  no topo da tela (é a resposta para "essa compra vai quebrar meu caixa?").
  `"sem_referencia"` acontece quando não há vendas suficientes no período
  para projetar — mostre como neutro, nunca como erro.
- `financeiro.custo_total_compras_sugeridas` (desembolso imediato/à vista) vs.
  `financeiro.custo_mensalizado_compras_sugeridas` (o mesmo custo distribuído
  pelo tempo real que a compra vai durar em estoque) — **são conceitos
  diferentes e a UI deveria mostrar os dois, com uma explicação de que o
  mensalizado é a comparação "justa" contra o faturamento projetado.** Uma
  compra pode ter desembolso alto mas impacto mensal saudável — não esconda
  essa nuance.

### 5.2. Resposta de `GET /api/historico/{periodo}`

```json
{
  "periodo": "mes_atual",
  "inicio": "2026-09-01",
  "fim": "2026-09-30",
  "n_pedidos_total": 42,
  "n_pedidos_validos": 39,
  "n_pedidos_cancelados_ou_devolvidos": 3,
  "taxa_cancelamento_percentual": 7.14,
  "faturamento_total": 18500.0,
  "unidades_total": 210.0,
  "ticket_medio": 474.36,
  "por_canal": {
    "Mercado Livre": { "faturamento": 12000.0, "unidades": 140.0, "pedidos": 25 },
    "Shopee": { "faturamento": 6500.0, "unidades": 70.0, "pedidos": 14 }
  },
  "por_categoria": { "Eletrônicos": { "faturamento": 9000.0, "unidades": 80.0, "pedidos": 15 } },
  "por_sku": { "SKU001": { "faturamento": 4500.0, "unidades": 45.0, "pedidos": 5 } }
}
```
Quando não há histórico ainda, o endpoint dá 404/501 (ver seção 4) — a UI
deve tratar essa ausência como "recurso ainda não disponível", não como bug.

---

## 6. Fluxos de UX que precisam ser preservados

1. **Upload por nome de arquivo, não por posição.** O usuário pode anexar os
   3 arquivos em qualquer ordem; eles são identificados pelo nome conter
   "venda"/"estoque"/"fornecedor". Deixe isso claro na UI (ex.: dica de
   nomear os arquivos, ou um preview mostrando qual planilha foi reconhecida
   como qual).
2. **Geração de documento é sob demanda, nunca automática.** Anexar as 3
   planilhas sozinho NÃO deve implicar "gerar relatório" — só quando o
   usuário pedir isso na mensagem. A API já decide isso sozinha (o campo
   `documents` vem vazio quando não foi pedido); o frontend só precisa
   respeitar isso e não fingir que sempre haverá documentos.
3. **Documentos vêm em markdown puro e precisam ser renderizados no
   navegador**, com opção de abrir em nova aba (como uma página HTML
   standalone, com o próprio CSS embutido) e opção de baixar como `.html` —
   importante porque o público-alvo (o dono do negócio) espera abrir isso em
   qualquer navegador, não só ver texto cru.
4. **Histórico de conversa e contexto de análise vivem no frontend**, não no
   servidor — cabe à UI guardar `history` e `analysis_context` (ex.: em
   estado do React, ou sessionStorage) e reenviá-los em cada chamada. Não há
   sessão/login no backend.
5. **Código de acesso opcional** (`X-Access-Code`): a UI deve ter uma forma
   discreta de configurar isso (ex.: um ícone de engrenagem com um campo de
   senha), guardado só no navegador (nunca em texto plano em local
   persistente demais — hoje usa `sessionStorage`).
6. **Indicador de "modo"** (`anthropic` vs `mock`): mostre isso com clareza —
   o dono do negócio precisa saber se está falando com a IA real ou com uma
   versão limitada de teste.

---

## 7. Regras de negócio que a UI deve respeitar no copy/tom

- Nunca sugira, mesmo visualmente, que uma compra foi ou será executada
  automaticamente. Botões/CTAs devem usar verbos como "ver", "analisar",
  "gerar relatório" — nunca "comprar" ou "confirmar pedido".
- O chat tem escopo fechado: só conversa sobre vendas, estoque e compras de
  e-commerce. Se o backend recusar responder algo fora de escopo, a UI deve
  simplesmente mostrar essa recusa como uma resposta normal do assistente
  (não precisa de tratamento especial, é só texto em `reply`).
- Números vêm sempre prontos do backend — a UI só formata (moeda, %, data),
  nunca recalcula.

---

## 8. Liberdade criativa (o que pode mudar completamente)

- Framework: pode usar React, Vue, Svelte, ou manter HTML/CSS/JS puro — não
  há preferência técnica, só a restrição de deploy da seção 9.
- Layout, paleta, tipografia, iconografia, animações: **totalmente livres**.
  O ponto de partida da seção 3 é só uma referência do que já existe, não uma
  exigência de manter.
- Pode propor uma experiência bem diferente de "chat" (ex.: um dashboard com
  um painel de chat lateral) desde que a interação principal (mandar
  mensagem + anexar CSVs + ver resposta) continue funcionando via o contrato
  da seção 4.
- Pode (e provavelmente deveria) desenhar visualizações melhores para os
  dados da seção 5: gráficos de cobertura de estoque, um heatmap de urgência
  por SKU, cards de KPI para o bloco `financeiro`, etc. — hoje isso é só
  tabelas markdown simples.

---

## 9. Restrição técnica de deploy (importante)

O backend é uma única função Python (FastAPI) no Vercel, configurada em
`vercel.json` com `builds`/`routes` (formato legado) apontando tudo para
`api/index.py`, que serve tanto a página (`GET /`) quanto os endpoints da
API. A página hoje é um único arquivo estático em `public/index.html`.

- **Opção mais simples (recomendada):** entregar o novo frontend como
  HTML/CSS/JS estático (um ou poucos arquivos, sem build step) para
  substituir `public/index.html` — zero mudança de configuração de deploy.
- **Se usar um framework com build step** (Next.js, Vite+React, etc.): terá
  que gerar um build estático (`output: "export"` / SPA build) e ajustar
  `vercel.json` para servir os arquivos gerados junto da função Python — isso
  precisa ser sinalizado explicitamente como uma mudança de infraestrutura,
  não só de frontend, antes de aplicar no projeto real.

---

## 10. Checklist do que a entrega deveria conter

- [ ] Interface completa de chat (enviar mensagem, anexar até 3 `.csv`, ver
      histórico da conversa).
- [ ] Renderização de `reply` (markdown) e dos `documents` (abrir/baixar como
      HTML standalone).
- [ ] Visualização rica dos dados de `analysis_context` (não só repassar a
      tabela markdown — usar os campos estruturados da seção 5.1 para uma UI
      melhor: badges de urgência, cards financeiros, comparação de
      fornecedores).
- [ ] Indicador de modo (`anthropic`/`mock`) e tratamento de erros (400/401/502)
      com mensagens amigáveis, nunca uma tela em branco ou um alert cru.
- [ ] Campo de código de acesso opcional (`X-Access-Code`).
- [ ] Tema claro/escuro (mantém ou redesenha — mas é um recurso já existente
      que o usuário final gosta).
- [ ] (Opcional/bônus) Uma tela ou seção usando `GET /api/historico` para
      mostrar faturamento/tendências por período, com tratamento gracioso
      para quando o recurso não está configurado (404/501).
