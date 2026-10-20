# Alfred — Agente de Compras (MVP)

**Alfred** é o agente de IA para o setor de compras de um e-commerce que
vende no Mercado Livre e na Shopee, com estoque compartilhado entre os dois
canais e compra de múltiplos fornecedores.

O sistema analisa vendas, estoque e fornecedores e gera um **relatório em
markdown** com sugestões de compra por SKU. **O sistema nunca compra
sozinho** — ele apenas recomenda; a decisão final é sempre de uma pessoa.

Todos os cálculos numéricos (previsão de demanda, cobertura de estoque,
ponto de pedido, quantidade sugerida, margem por fornecedor) são feitos em
Python puro com pandas/numpy (`src/forecast.py`, `src/analysis.py`). O papel da IA (`src/ai_report.py`)
é apenas priorizar, justificar e redigir o relatório final — o prompt
enviado ao modelo deixa isso explícito e proíbe recalcular qualquer número.

## Estrutura do projeto

```
/data           vendas.csv, estoque.csv, fornecedores.csv (dados fictícios)
/scripts        generate_data.py — gera os dados fictícios de forma reprodutível
                backtest_sintetico.py — roda o backtest comparativo e grava docs/backtest/
/config         calendario_comercial.json — datas comerciais, editável pelo cliente
/sql            migrations do Supabase (001_decisoes_compra.sql)
/docs/backtest  relatórios do backtest em dados sintéticos (HTML/XLSX/CSV)
/src
  ingest.py     lê e valida as 3 planilhas (colunas obrigatórias e tipos) e as
                colunas/arquivo opcionais da previsão (promoção, ruptura,
                categoria, promoções planejadas)
  forecast.py   previsão de demanda diária por SKU (Fase 2)
  calendario_comercial.py  lê/valida config/calendario_comercial.json
  analysis.py   calcula cobertura, ponto de pedido, qtd sugerida, estoque de
                segurança e margem a partir da previsão (média móvel 7/14/30
                como baseline e fallback)
  backtest.py   backtest da Fase 1 + comparação baseline × previsão (Fase 2)
  relatorio_backtest.py  relatório do backtest comparativo (HTML/XLSX/CSV)
  dados_sinteticos.py    histórico sintético com padrões conhecidos
  decisoes.py   registro das decisões do comprador, fechamento do ciclo,
                painel de aprendizado e exportação
  ai_report.py  monta o payload JSON, o prompt de chat e chama a API da
                Anthropic (ou gera mock); também monta os 3 documentos
                markdown separados usados pelo chat
  historico.py  histórico persistente de pedidos (opcional, via Supabase) e
                motor de agregação por período (janelas móveis e calendário)
  chat_logs.py  registro leve de conversas do chat (opcional, via Supabase),
                para melhoria retroativa do prompt a partir de dados reais
  main.py       CLI que roda o pipeline completo (relatório único)
/api/index.py   API FastAPI: serve o chat web e os endpoints /api/chat e /api/report
/public/index.html Interface de chat (estilo Claude) servida pela API
/public/dashboard.html Dashboard agregado do histórico de pedidos e uso do chat (rota /dashboard)
/tests          testes pytest (pytest na raiz roda só esta pasta)
/output         relatórios gerados pela CLI (relatorio_compras_<data>.md)
```

## 1. Instalar dependências

Recomendado usar um ambiente virtual:

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Requer Python 3.11+.

## 2. Gerar os dados fictícios

Os CSVs em `/data` já vêm prontos no repositório, mas podem ser
regenerados (de forma determinística, com seed fixo) a qualquer momento:

```bash
python scripts/generate_data.py
```

Isso cria ~18 SKUs de um catálogo genérico de e-commerce brasileiro, com 60
dias de histórico de vendas nos dois canais, incluindo cenários propositais
de risco de ruptura, excesso de estoque parado e um SKU com dois
fornecedores diferentes.

## 3. Configurar a ANTHROPIC_API_KEY (opcional)

O pipeline funciona **com ou sem** chave de API:

- **Sem `ANTHROPIC_API_KEY`**: roda em modo mock, gerando um markdown básico
  diretamente a partir dos dados calculados, sem nenhuma chamada de rede.
  Ideal para testar o pipeline sem gastar créditos.
- **Com `ANTHROPIC_API_KEY`**: o relatório final é escrito por um modelo da
  Anthropic (biblioteca `anthropic`), a partir do payload já calculado.

Para usar a API, exporte a variável de ambiente:

```bash
export ANTHROPIC_API_KEY="sua-chave-aqui"
```

Opcionalmente, escolha o modelo (padrão: `claude-sonnet-5`):

```bash
export ANTHROPIC_MODEL="claude-sonnet-5"
```

## 4. Rodar o pipeline

```bash
python src/main.py
```

Isso executa `ingest -> analysis -> ai_report` e salva o resultado em:

```
output/relatorio_compras_<data>.md
```

Também é possível apontar para outros arquivos de entrada ou pasta de
saída:

```bash
python src/main.py \
  --vendas data/vendas.csv \
  --estoque data/estoque.csv \
  --fornecedores data/fornecedores.csv \
  --saida-dir output
```

Use `python src/main.py --help` para ver todas as opções.

## 5. Rodar os testes

```bash
pytest tests/ -v
```

Os testes cobrem `analysis.py` (SKU sem vendas recentes, estoque zerado,
múltiplos fornecedores, excesso), a previsão componente a componente
(`test_forecast.py`, `test_calendario_comercial.py`), a recuperação de
padrões conhecidos em dados sintéticos (`test_forecast_sintetico.py`), o
backtest comparativo com o teste de ausência de vazamento temporal
(`test_backtest_comparativo.py`), o registro de decisões com o banco
indisponível (`test_decisoes*.py`, `test_api_decisoes.py`) e desempenho:
3.000 SKUs e 45.000 linhas de venda em menos de 5 s, inclusive no pior caso
da previsão (2 anos de histórico, categorias, promoções e estoque de
segurança calculado — ~3 s; `test_performance.py`).

## Interface de chat (web), sem terminal

O projeto expõe o mesmo pipeline como um chat estilo Claude, pronto para
deploy no [Vercel](https://vercel.com). Fluxo de uso:

1. Anexe as 3 planilhas **na mesma mensagem** (`vendas`, `estoque`,
   `fornecedores`, em qualquer ordem; arquivos de mensagens anteriores não
   são somados aos de uma nova mensagem). Formatos aceitos: `.csv`,
   `.xlsx`/`.xls` (2 MB cada), ou um único `.zip` com as 3 planilhas dentro
   (8 MB — arquivos de sistema como `__MACOSX/`/`.DS_Store` dentro do zip
   são ignorados automaticamente). Pode ser pelo botão "+" (abre o seletor
   de arquivo do sistema) ou **arrastando e soltando os arquivos em
   qualquer lugar da tela**.

   **A identificação de qual arquivo é qual planilha não depende só do
   nome.** Primeiro tenta pelo nome (`vendas.csv`, `estoque.xlsx` etc. — mais
   rápido, sem ambiguidade); se o nome não ajudar (ex.: `Planilha1.xlsx`,
   arquivo baixado direto do ERP com outro nome), o servidor tenta de novo
   olhando as **colunas de dentro** do arquivo e comparando contra os
   mesmos dicionários de sinônimo que já validam cada planilha
   (`ingest.identificar_planilha_por_conteudo`) — só assume uma
   identificação quando ela é claramente a melhor (cobre pelo menos metade
   das colunas esperadas e não empata com as outras 2 opções); em caso de
   dúvida real, devolve o controle ao usuário em vez de arriscar. No
   servidor, `ingest._ler_planilha` decide csv vs. Excel pela extensão do
   nome original do arquivo, e `ingest.extrair_arquivos_zip` faz a extração
   do `.zip` antes da leitura — tudo antes de chegar em `carregar_dados`,
   que continua exatamente igual.
   Só anexar não gera nada sozinho: o agente confirma o
   recebimento e espera você pedir a análise (ex.: *"analise as planilhas e
   sugira as melhores opções de compra"*) — pode ser na mesma mensagem ou em
   uma mensagem seguinte.

   A leitura das planilhas é tolerante a variações comuns do mundo real —
   não precisa ter exatamente os nomes de coluna do dataset fictício deste
   projeto. `src/ingest.py` reconhece sinônimos (ex.: `data_venda`,
   `prazo_entrega_dias`, `preco_custo_unitario`, `estoque_disponivel`),
   números em formato brasileiro (`R$ 1.234,56`), datas `dd/mm/aaaa`, e
   assume valores padrão seguros para colunas realmente opcionais que
   faltarem (`ativo`, `estoque_minimo`, `deposito`) — nunca inventando dados
   de negócio (preço, custo, quantidade). Tudo que foi mapeado ou assumido
   aparece no final da resposta do chat, para transparência. Se uma coluna
   essencial (ex.: `canal`) não existir de nenhuma forma reconhecível, o
   agente ainda assim recusa com uma mensagem clara em vez de adivinhar.
2. Quando você pedir a análise, o agente responde no chat com um resumo
   curto e gera **3 documentos markdown separados**, prontos para baixar:
   - `analise_vendas.md` — velocidade de venda por SKU/canal, destaques.
   - `analise_estoque.md` — estoque atual, cobertura em dias, ruptura estimada.
   - `plano_de_compras.md` — SKU, produto, quantidade sugerida, fornecedor
     recomendado, custo estimado, urgência, justificativa e pontos críticos.
     Também traz uma seção de **Saúde Financeira da Compra**: faturamento do
     período, faturamento projetado para o horizonte de compra (30 dias, no
     ritmo atual de vendas), desembolso imediato necessário, saldo projetado
     e uma classificação (Saudável/Atenção/Crítico) — para que uma sugestão
     de compra nunca apareça sem contexto de quanto a empresa fatura. Tudo
     calculado em `analysis.calcular_indicadores_financeiros`, nunca pela IA.

     **Importante sobre pedido mínimo (MOQ):** quando um fornecedor exige
     comprar mais unidades do que o necessário para 30 dias, essa compra vai
     durar vários meses em estoque. Comparar o custo *cheio* dela contra só
     um mês de faturamento exageraria o risco (poderia acusar "crítico"
     mesmo com as finanças saudáveis). Por isso o sistema calcula também um
     **custo mensalizado** (`analysis.calcular_mensalizacao_compra`): o
     mesmo custo, rateado pelo tempo real que a compra cobre — é esse valor
     que entra na classificação de saúde, com o desembolso imediato bruto
     sempre mostrado ao lado, sem ser escondido.

     **Sobre o termo "lucro":** o `saldo_projetado_apos_compras` é uma
     conta de fluxo de caixa (faturamento esperado menos custo mensal
     equivalente de reposição de estoque), não um cálculo contábil de lucro
     líquido (que também descontaria o custo dos produtos já vendidos,
     impostos, despesas fixas etc.). Isso já existe por SKU nos campos
     `margem_estimada`/`margem_percentual` (preço médio de venda menos
     custo do fornecedor).
3. Depois disso, você pode continuar a conversa (ex.: "por que o SKU008 está
   crítico?") — o agente responde usando os mesmos números já calculados,
   sem recalcular nada e sem inventar dados.

O assistente tem conhecimento de domínio (vendas multicanal, gestão de
estoque, procurement) fixado em `SYSTEM_PROMPT_CHAT` em `src/ai_report.py` —
já preparado mesmo antes de haver uma loja real conectada. Duas regras de
comportamento importantes, também fixadas nesse prompt:

- **Geração de documentos é sob demanda.** Anexar planilhas ou já ter uma
  análise no contexto não gera os 3 documentos automaticamente — só quando
  a mensagem pede explicitamente uma análise/relatório/sugestão de compra.
  Qualquer outra mensagem (cumprimento, pergunta pontual, confirmação de
  recebimento) recebe uma resposta de chat normal, sem documentos.
- **Escopo fechado.** O agente só conversa sobre vendas de e-commerce,
  estoque e compras/fornecedores. Perguntas fora desse escopo (ex.: sobre
  música, notícias, assuntos genéricos) recebem uma recusa curta explicando
  a especialidade, em vez de uma resposta genérica.

**A conversa sobrevive a um F5.** A conversa atual (mensagens + a última
análise, com os SKUs e o impacto financeiro) é salva em `localStorage`, só
neste navegador, e restaurada automaticamente ao carregar a página — sem
isso, atualizar a página apagava tudo e obrigava a reenviar as planilhas.
Nada disso é enviado ao servidor: é puramente local, então cada
computador/navegador do setor de compras mantém sua própria última
conversa. O botão "↺" no topo (**Nova conversa**) limpa esse armazenamento
local e volta à tela inicial — o histórico de vendas salvo no Supabase
(seção abaixo) não é afetado por nenhuma dessas duas ações.

**Por que a resposta é rápida mesmo com IA real ativada:** a IA nunca
escreve as tabelas dos documentos. Quando `ANTHROPIC_API_KEY` está
configurada, o modelo só decide *se* deve gerar os 3 documentos e escreve a
mensagem curta do chat (poucas centenas de tokens); as tabelas em si são
sempre montadas em Python a partir do mesmo payload calculado por
`analysis.py` — instantâneo e sem risco de a IA errar um número ao
transcrevê-lo. Isso também evita o principal motivo de respostas lentas ou
que "travam": pedir para o modelo reescrever dezenas de linhas de tabela é
uma tarefa cara de gerar (mais tokens de saída = mais tempo) e, em
plataformas como o Vercel, pode facilmente estourar o tempo máximo de
execução de uma função serverless.

**Passo a passo para publicar no Vercel:**

1. Faça login em [vercel.com](https://vercel.com) e clique em "Add New… →
   Project".
2. Importe este repositório do GitHub (`Indragy/sells_system_ecom`).
3. O Vercel detecta o `vercel.json` automaticamente — não é necessário
   configurar build command nem output directory.
4. Em **Project Settings → Environment Variables**, configure:
   - `ANTHROPIC_API_KEY` (opcional) — sem ela, o chat roda em modo mock
     (documentos gerados diretamente dos dados, sem custo de API, mas sem
     conversa livre).
   - `APP_ACCESS_CODE` (recomendado antes de tornar a URL pública) — veja
     a seção de Segurança abaixo.
   - `SUPABASE_URL` e `SUPABASE_SERVICE_ROLE_KEY` (opcional) — ativa o
     histórico persistente de pedidos, veja a seção abaixo.
5. Clique em **Deploy**. A cada novo push na branch conectada, o Vercel
   republica automaticamente.

**Testar localmente antes do deploy:**

```bash
pip install -r requirements.txt
uvicorn api.index:app --reload
# abra http://127.0.0.1:8000 — a própria API serve o chat em "/" e o
# endpoint em "/api/chat", exatamente como no Vercel.
```

> Nota: cada mensagem no chat pode disparar uma chamada real à API da
> Anthropic quando `ANTHROPIC_API_KEY` estiver configurada — isso tem
> custo. O `APP_ACCESS_CODE` (abaixo) evita que a URL pública seja usada
> por qualquer pessoa que a encontre.

## Histórico persistente de pedidos (opcional)

Por padrão, cada análise só enxerga os dados do upload mais recente — não há
memória entre uploads. `src/historico.py` adiciona uma camada opcional que
guarda **todo pedido já importado, para sempre**, em um banco Postgres
(Supabase), permitindo consultas por período mesmo depois de vários uploads
diferentes.

Como funciona:

- Cada linha de `vendas.csv` é gravada na tabela `pedidos_historico`, com
  dedup por `id_pedido` (ou um id gerado a partir do conteúdo da linha,
  quando a planilha não traz um identificador de pedido) — reenviar o mesmo
  arquivo nunca duplica pedidos, e um upload novo nunca apaga o histórico
  já importado (é sempre um upsert incremental).
- Cada importação registra um snapshot em `snapshots_importacao` (quantas
  linhas vieram, quantas eram novas vs. já existentes) — só para auditoria,
  nunca usado em nenhum cálculo de negócio.
- O motor de agregação (`historico.calcular_metricas_periodo` /
  `consultar_periodo`) é puro Python/pandas, sem I/O — calcula faturamento,
  unidades, número de pedidos, ticket médio, taxa de cancelamento e a
  quebra por canal/categoria/SKU, tanto para janelas móveis (7, 30, 90, 180,
  365 dias) quanto para períodos de calendário (semana, mês, trimestre,
  semestre, ano — atual e anterior). Veja `tests/test_historico.py` para os
  cálculos de referência (recalculados manualmente com pandas puro e
  comparados exatamente).
- Consulte via `GET /api/historico` (lista os períodos disponíveis) e
  `GET /api/historico/<periodo>` (ex.: `/api/historico/mes_atual`,
  `/api/historico/trimestre_anterior`).

**Ativar:**

1. Crie um projeto Supabase (gratuito) em [supabase.com](https://supabase.com)
   ou use um que já tenha.
2. Em **Project Settings → API**, copie a **Project URL** e a chave
   **service_role** (não a `anon`/`public` — o backend precisa da service
   role para gravar no banco; ela nunca deve ir para o navegador).
3. Configure `SUPABASE_URL` e `SUPABASE_SERVICE_ROLE_KEY` como variáveis de
   ambiente (no Vercel: Project Settings → Environment Variables; local:
   `export`).
4. As tabelas (`pedidos_historico`, `snapshots_importacao`) já têm Row Level
   Security habilitado e sem nenhuma policy pública — só a `service_role`
   (usada pelo backend) consegue ler/gravar; o navegador nunca acessa o
   Supabase diretamente.

Sem essas variáveis configuradas, o histórico persistente fica
silenciosamente inativo: a análise de cada upload continua funcionando
normalmente (como sempre funcionou), e `/api/historico/<periodo>` responde
`501` explicando o que falta em vez de quebrar.

## Registro de uso do chat (chat_logs)

Usando o mesmo Supabase do histórico de pedidos (`SUPABASE_URL`/
`SUPABASE_SERVICE_ROLE_KEY`, ver seção acima), cada mensagem do chat grava um
registro de **metadados** na tabela `chat_logs` (`src/chat_logs.py`): o modo
(`anthropic`/`mock`), se gerou documentos, se a pergunta pediu um período do
histórico, e o timestamp. **Nunca grava o texto da pergunta, o texto da
resposta, o conteúdo das planilhas nem o payload de análise** — por ser um
sistema demonstrativo, o escopo é deliberadamente mínimo: só o que o
dashboard realmente usa para as estatísticas de uso, nada de reter o teor de
conversas que ninguém vai revisar. RLS habilitado, mesmo padrão das outras
tabelas: só a `service_role` acessa.

> Versões anteriores deste projeto também gravavam o texto completo de cada
> pergunta/resposta (pensando em montar um eval a partir de conversas reais
> no futuro). Isso foi removido: as colunas `mensagem_usuario`/`resposta_ia`
> foram apagadas da tabela e o código parou de as preencher.

Best-effort, igual ao histórico de pedidos: sem o Supabase configurado, ou se
a gravação falhar por qualquer motivo, o chat continua respondendo
normalmente — isso nunca pode ser a causa de uma resposta não chegar ao
usuário.

## Dashboard do banco de dados

Página em `/dashboard` (link no ícone 📊 do cabeçalho do chat) com uma visão
agregada de tudo que está salvo no Supabase — não é mais uma análise de um
único upload, é o histórico completo somado ao longo do tempo:

- **Histórico de pedidos**: faturamento total, pedidos válidos, ticket médio
  e taxa de cancelamento de todo o período já importado; gráfico de
  faturamento mensal dos últimos 12 meses (com tooltip ao passar o mouse);
  faturamento por canal (Mercado Livre x Shopee); top 10 SKUs por
  faturamento.
- **Despesas e lucro bruto (estimados)**: quando pelo menos um pedido do
  período tem um SKU com fornecedor cadastrado, o gráfico de faturamento
  mensal ganha mais duas linhas — Despesas (CMV) e Lucro bruto — e o resumo
  geral ganha os KPIs correspondentes + margem bruta %. Ver detalhes de como
  isso é calculado logo abaixo.
- **Uso do chat**: quantas interações já aconteceram, quantas geraram
  documentos, quantas consultaram um período do histórico, IA real x modo
  mock, e os períodos mais perguntados.

### De onde vêm as despesas e o lucro

O histórico persistente (`pedidos_historico`) só guardava, até aqui, o preço
de **venda** de cada pedido — nunca o custo, então não havia como calcular
despesa ou lucro de forma alguma. Agora, toda vez que as 3 planilhas são
enviadas juntas no chat, o Alfred calcula o custo médio de cada SKU entre os
fornecedores da planilha `fornecedores` daquele upload e grava, junto com
cada pedido de venda, um `custo_unitario_estimado`/`custo_total_estimado`
(`api/index.py`, `historico.preparar_pedidos_para_upsert`).

Duas coisas importantes sobre o número que aparece:

- **É sempre uma estimativa de CMV (custo da mercadoria vendida), nunca uma
  despesa contábil completa.** O sistema não tem (e não é seu escopo ter)
  nenhum jeito de saber sobre aluguel, salários, marketing ou qualquer outro
  custo operacional — "lucro bruto" aqui é estritamente `faturamento − custo
  do fornecedor pelas unidades vendidas`, nunca lucro líquido.
- **SKU sem fornecedor cadastrado no momento do upload fica com custo
  desconhecido (`null`), nunca um valor inventado.** Se só parte dos pedidos
  do período tem custo conhecido, o dashboard mostra um aviso de "estimativa
  parcial" e calcula despesas/lucro só sobre esse subconjunto — nunca mistura
  a despesa de um pedido com o faturamento de outro sem relação
  (`historico._calcular_despesas_e_lucro`).

Pedidos importados **antes** dessa mudança não têm custo estimado (a coluna
fica `null` para eles) — só passam a ter a partir do próximo upload que
inclua a planilha de fornecedores.

**Filtro por data**: dois seletores (`De`/`Até`) no topo da página restringem
tudo — resumo geral, série mensal, canal, top SKUs e uso do chat — a um
período escolhido, em vez de somar o histórico inteiro de uma vez. Sem
filtro, mostra tudo (comportamento padrão). Os seletores já vêm limitados ao
intervalo real de datas que existe no histórico (`intervalo_disponivel`, que
a API devolve junto dos dados). Isso resolve o problema de análises de
períodos diferentes (ex.: dados de teste antigos e dados reais novos) se
misturarem sem distinção nos números agregados.

Consome um único endpoint, `GET /api/dashboard?desde=AAAA-MM-DD&ate=AAAA-MM-DD`
(`api/index.py`, os dois parâmetros são opcionais), que só lê dados já
persistidos — nenhum cálculo novo, tudo reaproveita
`historico.calcular_metricas_periodo`/`historico.serie_mensal`/
`historico.filtrar_por_data` e `chat_logs.obter_estatisticas`. Mesmo padrão
de degradação graciosa dos outros endpoints: `501` quando o Supabase não
está configurado, e cada seção mostra "ainda não há dados" (ou "nenhum
pedido nesse período", quando o filtro é o motivo) em vez de quebrar.

As cores dos gráficos foram escolhidas e validadas com a skill de
visualização de dados (separação perceptível para daltonismo, contraste
mínimo contra o fundo do Alfred em claro e escuro) — nunca reaproveita a cor
de marca (`--accent`) para codificar dado, só para elementos de interface.

## Fase 2 — Previsão de demanda (`src/forecast.py`)

A velocidade de venda da Fase 1 (média móvel ponderada 7/14/30) foi
substituída por uma **previsão diária por SKU**. Ela entra na cobertura, no
ponto de pedido, no risco de ruptura, na quantidade sugerida e no estoque de
segurança. A média móvel continua sendo calculada, como **baseline** de
comparação (`velocidade_media_movel`) e como **fallback** automático, com
aviso, se a previsão falhar (`analisar_skus(..., metodo="media_movel")` força
o método antigo).

**Sem dependência nova:** tudo em numpy/pandas. scipy + statsmodels somariam
cerca de 154 MB descompactados ao bundle da Vercel; Prophet e statsforecast,
ainda mais (Stan, numba). O cálculo é vetorizado sobre uma matriz SKU × dia,
sem laço Python por SKU no histórico.

Componentes (todos com teste; constantes documentadas no topo do módulo):

| Componente | Como funciona |
|---|---|
| Demanda base | Média dos dias válidos de uma janela de 28/56/112 dias, depois de cortar picos acima de mediana + 3,5 × max(1,4826·MAD, √mediana). |
| Ruptura (dado censurado) | Dia com `em_ruptura` fica **fora** da conta, não vira demanda zero. Sem a coluna: uma sequência final de zeros improvável para o giro (P < 1%) num SKU com estoque zerado é inferida como ruptura. Dias antes da 1ª venda não contam. |
| Tendência | Últimas 4 semanas ÷ 4 anteriores, amortecida (0,98/dia) e limitada a 0,70–1,30× a base. |
| Sazonalidade | Semanal (16 semanas) e anual (por mês, só com 12+ meses; com 2 anos remove a tendência ano contra ano). Herança por volume: SKU → categoria → loja. |
| Datas comerciais | `config/calendario_comercial.json`, editável pelo cliente: regra fixa, n-ésimo dia da semana do mês ou datas avulsas, com janela antes/depois. O efeito é **medido** nas ocorrências passadas (categoria ou loja). Sem histórico, só vale o `fator_manual` informado pelo cliente; sem nenhum dos dois, nenhum efeito. Outro arquivo pode ser apontado por `ALFRED_CALENDARIO_COMERCIAL`. |
| Promoções | Lift = dias com promoção ÷ média local (±14 dias) sem promoção; por SKU, categoria ou loja. Fonte: coluna `em_promocao`, ou preço do dia 15% ou mais abaixo da mediana (sinalizado como "inferida pelo preço"). O lift só é aplicado nos dias do arquivo opcional **`promocoes_planejadas.csv`** (`sku` ou `categoria`, `data_inicio`, `data_fim`, `descricao`). Sem histórico de promoção, nenhum efeito, e um aviso no SKU. |
| Intermitente / histórico curto | Mais de 50% de dias sem venda: Croston/SBA. Menos de 28 dias: média robusta. Os dois saem com confiança **baixa**. |
| Erro, intervalo e confiança | Erro medido em origens semanais do próprio histórico: σ da soma de 7 dias e expoente β de crescimento até 28 dias (σ_h = σ₇·(h/7)^β). Intervalo P10/P90 = previsão ± 1,2816·σ_h. Confiança alta/média/baixa pelo WAPE (até 30% / até 60% / acima). |
| Estoque de segurança | z(ABC) × σ do erro **no lead time** (`calculado_erro_previsao`). Override manual e métodos da Fase 1 continuam valendo quando não há erro medido. |

Cada SKU traz `justificativa_previsao` com os números usados, por exemplo:
"demanda base 9,9/dia (média robusta de 28 dias), tendência −7%, dia da
semana de 0,89 (quinta) a 1,13 (segunda) (SKU 72% + loja 28%), Black Friday
×2,10 em 7 dia(s) (medido na loja), promoção planejada +40% em 3 dia(s),
previsão 9,1/dia em 30 dias (total 274; pessimista 255, otimista 292)". Traz
também `confianca_previsao`, `avisos_previsao` e `fatores_aplicados`. O
plano de compras ganha a seção **Previsão de Demanda**, com a lista
**Previsões Pouco Confiáveis** e as premissas. A IA recebe tudo pronto e é
instruída a nunca ajustar nenhum número.

Colunas e arquivo novos são opcionais: sem eles, tudo funciona como antes.
No chat, um 4º arquivo com "promo" no nome é lido como promoções planejadas.

## Backtest comparativo: baseline × previsão

`backtest.comparar_metodos` faz um backtest em janela deslizante (rolling
origin, 8 origens semanais por padrão):

- Em cada origem, a média móvel e a previsão recalculam a política
  (`analisar_skus`) usando **somente vendas anteriores à origem**. Isso tem
  teste dedicado: um espião em toda chamada e uma origem com o futuro
  alterado.
- A mesma política (ponto de pedido, MOQ, lead time) é simulada dia a dia
  sobre a mesma demanda real, a partir do mesmo estoque inicial.

Métricas por SKU, categoria e total:

- WAPE e viés;
- dias de ruptura;
- margem e faturamento perdidos;
- capital imobilizado médio, excesso e custo do capital (2%/mês).

A previsão só é **aprovada** se o custo total (margem perdida + custo do
capital) for menor que o do baseline. Os SKUs em que piorou são listados.

```bash
python scripts/backtest_sintetico.py          # cenários sintéticos -> docs/backtest/
python scripts/backtest_sintetico.py --vendas v.csv --estoque e.csv --fornecedores f.csv  # dados reais
```

Também por API: `POST /api/backtest/comparar` (`formato=json|html|xlsx|csv`).
O tempo é de ~3 s por origem para 3.000 SKUs (8 origens ≈ 25 s): cabe em
função serverless com limite de 60 s; para catálogos maiores, use o script.

Resultado em dados sintéticos (`docs/backtest/`, 40 SKUs, 4 categorias):

| Período avaliado | WAPE base → prev. | Dias de ruptura | Ganho no custo total | Piorou |
|---|---|---|---|---|
| nov–dez (BF + fim de ano) | 20,3% → 9,2% | 159 → 50 | R$ 200 mil | 6/40 SKUs |
| ago–set (sem pico) | 11,9% → 9,7% | 34 → 21 | R$ 5,6 mil | 19/40 SKUs |

Nos períodos sem pico, a vantagem é pequena: a previsão troca um pouco mais
de capital por menos ruptura, e quase metade dos SKUs piora por valores
pequenos. A previsão foi aprovada nos 12 cenários testados (3 períodos × 4
sementes).

## Registro de decisões do comprador (`src/decisoes.py`)

Cada sugestão é guardada com o que o comprador decidiu de fato e, depois do
período, com o resultado real. Isso serve de base de avaliação e para RAG,
e no futuro pode justificar fine-tuning. **Nada é treinado nesta fase.**

1. **Tabela**: aplique `sql/001_decisoes_compra.sql` no Supabase. Ela cria
   `decisoes_compra` e `resultados_decisao`, com RLS e acesso só pela service
   role. Cada registro guarda:
   - tenant, análise e versões do código e do método;
   - snapshot do contexto: estoque, previsão, cobertura, lead time,
     fornecedor e quantidade sugeridos, urgência e fatores;
   - decisão (aceitou/ajustou/recusou/adiou), quantidade e fornecedor finais;
   - motivos padronizados, comentário e pseudônimo de quem decidiu.

   Um único tenant hoje, configurado por `ALFRED_TENANT_ID` (padrão `padrao`).
2. **Interface**: em cada card de SKU há os botões Aceitar, Ajustar, Recusar
   e Adiar, além de "Aceitar todas as sugestões" (ajuste só as exceções). O
   ajuste pede quantidade e/ou fornecedor e um motivo em chips. No chat basta
   dizer, por exemplo, "aceito tudo, mas compra só 50 do SKU001 porque o preço
   subiu": a ferramenta `registrar_decisoes` só transcreve, e a validação é
   em Python.
3. **Banco pausado ou fora do ar**: a análise nunca para. As decisões voltam
   como `pendentes` e ficam guardadas no navegador, com o aviso "N decisões
   aguardando envio" e as opções "Tentar agora" e "Baixar CSV". O reenvio é
   automático ao abrir a página (`POST /api/decisoes/reenviar`, idempotente
   por tenant + análise + SKU). O timeout do banco é de 5 s.
4. **Fechamento do ciclo**: `POST /api/decisoes/fechar-ciclo` recebe as
   planilhas de vendas e estoque do período seguinte e registra, por
   decisão, o vendido, os dias de ruptura, o estoque final, o erro da
   previsão e o resultado (vendeu/rompeu/sobrou).
5. **Painel de aprendizado** (`/dashboard` e `GET /api/decisoes/painel`):
   - aceitação e correção por categoria, motivo e confiança da previsão;
   - compra final ÷ sugerida;
   - erro da previsão quando o comprador corrigiu × quando aceitou;
   - sugestões de onde melhorar o modelo, por regras fixas e com os números.
6. **Exportação** (`GET /api/decisoes/exportar?formato=jsonl|csv`): contexto,
   sugestão, decisão, resultado e um texto pronto para indexação em RAG.
7. **Privacidade**: o snapshot usa uma lista branca de campos. O comentário
   passa por filtro de CPF/CNPJ, e-mail, telefone e CEP. Quem decidiu é
   gravado como hash; o pseudônimo do navegador nunca é enviado à IA.

## Base de conhecimento de domínio (estoque, compras e e-commerce)

`data/conhecimento/` guarda 3 arquivos Markdown com fórmulas, frameworks e
regras de negócio de gestão de estoque (curva ABC/XYZ, ponto de reposição,
estoque de segurança, EOQ, giro), compras/fornecedores/marketplace (MOQ,
condições de pagamento, sazonalidade, taxas do Mercado Livre e da Shopee) e
indicadores financeiros (markup vs. margem, margem de contribuição, GMROI,
capital de giro) — cada um termina com uma seção "Nossas regras específicas"
para preencher com as políticas reais do negócio.

`ai_report._carregar_conhecimento_dominio()` lê os 3 arquivos uma vez na
importação do módulo e `_montar_system_chat()` anexa esse texto ao final de
`SYSTEM_PROMPT_CHAT`, como um único bloco `system` com
`cache_control: {"type": "ephemeral"}` — a Anthropic cobra o preço cheio só
na primeira mensagem de cada janela de cache; as seguintes leem o prefixo já
cacheado a ~10% do custo. Optou-se por isso em vez de RAG (embeddings +
banco vetorial) porque o corpus inteiro (~10 mil tokens) cabe folgado no
contexto — RAG só compensaria se a base crescesse a dezenas de arquivos.
A regra inegociável do prompt continua valendo integralmente: esse material
explica o raciocínio (fórmulas, frameworks), mas nenhum número sugerido ao
usuário pode vir daqui — todo número sempre vem do payload calculado em
Python.

## Segurança

Pensado desde já para a futura integração com as lojas reais do Mercado
Livre e Shopee (estoque e fornecedores de verdade):

- **A `ANTHROPIC_API_KEY` nunca sai do servidor.** Ela é lida apenas de
  variável de ambiente em `api/index.py`/`src/ai_report.py`; o navegador
  nunca a recebe, e ela nunca é logada.
- **Código de acesso opcional (`APP_ACCESS_CODE`).** Se definida, todo
  `/api/chat` e `/api/report` exige o header `X-Access-Code` correspondente
  (a interface de chat pede esse código uma vez, no ícone de engrenagem, e
  guarda em `sessionStorage` — nunca em disco). Sem essa variável, o acesso
  fica aberto (conveniente só em desenvolvimento local).
- **Uploads validados antes de tocar em pandas:** extensão `.csv`
  obrigatória, no máximo 3 arquivos, limite de 2MB por arquivo — tudo em
  memória, nada é gravado em disco.
- **Erros nunca vazam detalhes internos:** falhas inesperadas retornam uma
  mensagem genérica ao cliente; apenas erros de validação de dados
  (`SchemaError`) retornam uma explicação específica, pensada para o
  usuário corrigir a planilha.
- **Sem CORS liberado:** a API só responde ao próprio front-end (mesma
  origem); não há `Access-Control-Allow-Origin: *`.
- **Para a integração futura com Mercado Livre/Shopee:** quando os tokens
  de OAuth dessas plataformas entrarem no projeto, sigam o mesmo padrão já
  usado aqui — só em variáveis de ambiente, nunca hard-coded ou versionados
  no git — e tratem qualquer dado vindo da API do marketplace como entrada
  não confiável (valide antes de repassar para `analysis.py`, do mesmo jeito
  que `ingest.py` já valida as planilhas hoje).

## Estrutura do relatório da CLI

O `python src/main.py` (linha de comando) continua gerando um único
relatório em markdown, com estas seções:

1. **Resumo Executivo** — visão geral do estado das compras.
2. **Lista Priorizada de Compras** — tabela com SKU, produto, quantidade
   sugerida, fornecedor recomendado, custo estimado, urgência e justificativa.
3. **Alertas de Risco** — SKUs com risco de ruptura antes da chegada de um
   novo pedido.
4. **Itens sem Ação Necessária** — SKUs saudáveis, com excesso de estoque
   ou sem giro recente.
