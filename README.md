# Alfred — Agente de Compras

**Alfred** é um agente de IA para o setor de compras de e-commerces que
vendem em vários canais (Mercado Livre, Shopee, Amazon, TikTok Shop e site
próprio) com estoque compartilhado, Full/FBA e vários fornecedores.

Ele lê três planilhas (vendas, estoque e fornecedores), calcula o que
comprar, de quem e quanto, e entrega um plano de compras com alertas e a
rastreabilidade de cada número. **O Alfred nunca compra sozinho** — só
recomenda; a decisão é sempre de uma pessoa.

**Fronteira código × IA.** Todo cálculo (venda média, cobertura, ponto de
pedido, quantidade, fornecedor, margem) é Python determinístico
(`src/analysis.py`). A IA (Anthropic) só prioriza, alerta e redige, e cada
número, data ou código de produto que ela escreve é conferido contra os
dados antes de aparecer (`src/validador_ia.py`); se não bater, sai a versão
calculada. Sem a IA (fora do ar, sem chave ou teto de gasto do dia), o
Alfred entrega o plano só com as contas.

**Modos do Alfred.** No topo do chat você escolhe o modo: **Econômico**
(menor custo por unidade, com calculadora de cotação), **Lucro Máximo**
(ranking por rentabilidade real, projeção de caixa e bloqueio de compras
arriscadas) ou **Análise Completa** (mercado, tendências e rascunhos de
conteúdo por fontes oficiais ou autorizadas). Ferramentas em `/ferramentas`.
Detalhes em `docs/MODOS.md`.

Documentos de referência: operação e falhas (`docs/OPERACAO.md`),
desempenho (`docs/DESEMPENHO.md`), plano de saída de fornecedores
(`docs/PLANO_DE_SAIDA.md`), decisões de arquitetura (`docs/adr/`),
licenças (`LICENSE`, rascunho; `docs/LICENCAS_TERCEIROS.md`).

## Estrutura do projeto

```
/api/index.py        monta o app FastAPI (valida configuração, proteções, rotas)
/src
  rotas/             rotas HTTP por assunto (chat, análises/exportação, conta, histórico, páginas, voz, modos)
  modos/             Modos do Alfred: um arquivo por modo, registrados em modos/registro.py
  nucleo_financeiro.py  contas dos modos (custo desembarcado, lucro real, payback, caixa semanal)
  parametros_financeiros.py  taxas por canal e limites da empresa (editáveis na interface)
  cotacao.py, lucro_maximo.py, mercado/, ferramentas_modos.py  modos Econômico, Lucro Máximo e Análise Completa
  fontes/            FonteDeDados: planilhas (em produção) e base dos adaptadores de marketplace
  ingest.py          leitura e validação das planilhas (rejeição por linha, cabeçalho, ";", duplicados)
  analysis.py        regras de compra (cobertura, ponto de pedido, MOQ/caixa, Full por canal, fornecedor)
  forecast.py        previsão de demanda (com teto e piso na média de 30 dias)
  payload_analise.py pacote de dados da análise e ajustes do chat (teto de orçamento, promoção)
  documentos.py      documentos markdown montados em Python (plano, alertas, rastreabilidade)
  ia_prompts.py      textos enviados à IA (dados marcados como não confiáveis)
  ai_report.py       conversa com a IA: tempo limite, conferência, custo, falha
  validador_ia.py    conferência de números/datas/SKUs do texto da IA, frase a frase
  contexto_assinado.py  assinatura da análise guardada no navegador
  cota_ia.py         teto diário de gasto com IA por empresa
  config_ia.py       modelo, tempos, retentativas e preços (custo estimado)
  auth.py, assinatura.py, conta.py, protecao.py, registro.py  login, Stripe, LGPD, proteções, registro
/supabase/migrations banco do zero (testado por scripts/testar_migracoes.sh)
/tests               ~600 testes (pytest), incluindo a bateria T01–T21 da auditoria e teste de carga
/avaliacao           bateria com gabarito do auditor e relatórios
/alfred-saas, /alfred-mcp  fora do produto (ver docs/adr/0001-nucleo-unico.md)
```

## Instalação do zero

1. **Python 3.11** e as dependências:
   ```bash
   python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements-dev.txt
   ```
2. **Testes** (devem passar todos):
   ```bash
   python -m pytest -q -p no:cacheprovider tests
   ruff check .
   ```
3. **Rodar no seu computador, sem login** (modo local — só atende este computador):
   ```bash
   ALFRED_MODO_LOCAL=1 uvicorn api.index:app --port 8000
   ```
   Abra http://127.0.0.1:8000/app e envie as planilhas de `data/`.
4. **Banco (Supabase)**: aplique as migrações de `supabase/migrations/` em
   ordem (no painel SQL do Supabase ou `supabase db push`). Para conferir num
   Postgres vazio: `scripts/testar_migracoes.sh`.
5. **Produção**: configure as variáveis de `.env.example` (login, Stripe,
   dados da empresa para Termos/Privacidade, IA). Sem login configurado o
   Alfred se recusa a subir fora do modo local.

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

São cerca de 600 testes: regras de compra (bateria T01–T21 com gabarito do
auditor), importação de planilhas reais, conferência do texto da IA,
segurança (login, isolamento por empresa, Stripe, limites), operação (tempo,
falha da IA) e um teste de carga com 5.000 SKUs. O CI roda tudo com
cobertura mínima de 85%, ruff, o banco do zero e o npm audit.

## Interface de chat (web), sem terminal

O projeto expõe o mesmo pipeline como um chat estilo Claude, pronto para
deploy no [Vercel](https://vercel.com). Fluxo de uso:

1. Anexe as 3 planilhas **na mesma mensagem** (`vendas`, `estoque`,
   `fornecedores`, em qualquer ordem; arquivos de mensagens anteriores não
   são somados aos de uma nova mensagem). Formatos aceitos: `.csv`,
   `.xlsx`/`.xls` (4 MB cada), ou um único `.zip` com as 3 planilhas dentro
   (4 MB, com até 40 MB de planilhas dentro — arquivos de sistema como `__MACOSX/`/`.DS_Store` dentro do zip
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
   - `SUPABASE_URL`, `SUPABASE_ANON_KEY` e `SUPABASE_SERVICE_ROLE_KEY`
     (obrigatórias fora do seu computador) — login dos clientes e dados
     separados por empresa; sem elas o Alfred se recusa a subir.
5. Clique em **Deploy**. A cada novo push na branch conectada, o Vercel
   republica automaticamente.

**Testar localmente antes do deploy:**

```bash
pip install -r requirements.txt
ALFRED_MODO_LOCAL=1 uvicorn api.index:app --reload   # sem login: só atende este computador
# abra http://127.0.0.1:8000 — a própria API serve o chat em "/" e o
# endpoint em "/api/chat", exatamente como no Vercel.
```

> Nota: cada mensagem no chat pode disparar uma chamada real à API da
> Anthropic quando `ANTHROPIC_API_KEY` estiver configurada — isso tem
> custo. Fora do seu computador o Alfred só sobe com login configurado
> (`SUPABASE_URL` + `SUPABASE_ANON_KEY`); o modo local
> (`ALFRED_MODO_LOCAL=1`) não tem login e recusa pedidos de outras máquinas.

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
resposta, o conteúdo das planilhas nem o payload de análise** — por
minimização de dados (LGPD), o escopo é deliberadamente mínimo: só o que o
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

## Base de conhecimento (RAG)

`knowledge/` tem a base de conhecimento do Alfred: 27 documentos de texto
próprio (ponto de pedido, cobertura, estoque de segurança, lead time, curva
ABC/XYZ, MOQ e caixa, fornecedor alternativo, prazo x à vista, ruptura e
datas fortes, Full/FBA, margem e markup, ROAS mínimo, devoluções, DIFAL e
ICMS-ST, reputação, operação nos marketplaces e as regras de cálculo do
próprio Alfred), cada um com cabeçalho de origem e validade.

A cada mensagem, `src/rag.py` busca até 5 trechos relevantes (a partir dos
alertas da análise e da pergunta) e manda à IA num bloco separado dos dados.
A IA cita o trecho usado, por exemplo `[lead-time#2]`; citação de trecho que
não foi enviado faz a resposta ser trocada pela versão calculada. Regras
próprias de um cliente ficam em `knowledge/empresas/<id da empresa>/` e só
aparecem para essa empresa. Decisões e medições: `docs/adr/0002-rag.md`;
avaliação: `python avaliacao/rag/avaliar.py reservado`.

## Segurança

Pensado desde já para a futura integração com as lojas reais do Mercado
Livre e Shopee (estoque e fornecedores de verdade):

- **A `ANTHROPIC_API_KEY` nunca sai do servidor.** Ela é lida apenas de
  variável de ambiente em `api/index.py`/`src/ai_report.py`; o navegador
  nunca a recebe, e ela nunca é logada.
- **Login individual por empresa (Supabase Auth, `src/auth.py` +
  `public/auth.js`).** Cada cliente cria a conta com e-mail e senha (hash
  bcrypt feito pelo próprio Supabase Auth — o Alfred nunca vê a senha),
  confirma o e-mail e pode recuperar a senha. Toda rota de dados exige
  `Authorization: Bearer <token>`, conferido no Supabase a cada requisição
  (cache de 60 s; o logout invalida na hora). Cada empresa só lê e grava
  os próprios dados: `tenant_id` = id do usuário, aplicado pelo servidor
  em toda consulta (nunca o que vem do navegador). Em produção o app se
  recusa a subir sem `SUPABASE_URL`, `SUPABASE_ANON_KEY` e
  `SUPABASE_SERVICE_ROLE_KEY`; sem elas, em desenvolvimento local, não há
  login (todas as requisições usam um usuário local). O antigo
  `APP_ACCESS_CODE` foi removido.
- **Assinatura paga (Stripe, `src/assinatura.py`).** Toda rota de dados
  exige assinatura `active` ou `trialing` (402 com o motivo e o caminho
  para resolver, caso contrário; 503 — nunca acesso liberado — se não der
  para conferir). O estado vem só do webhook `/api/stripe/webhook`, cuja
  assinatura é sempre conferida com `STRIPE_WEBHOOK_SECRET`. Cancelar,
  trocar cartão/plano e baixar faturas é feito no Portal do Cliente do
  Stripe. Configuração no Stripe: criar o produto/preço mensal, ligar o
  Customer Portal (Settings → Billing → Customer portal), ligar o envio de
  recibos por e-mail (Settings → Emails) e cadastrar o webhook
  `https://<seu-domínio>/api/stripe/webhook` com os eventos
  `checkout.session.completed`, `customer.subscription.*`,
  `invoice.paid` e `invoice.payment_failed`.
- **Banco versionado:** as mudanças de esquema ficam em
  `supabase/migrations/` (aplicar em ordem no SQL Editor do Supabase ou com
  `supabase db push`). RLS ligado em todas as tabelas, sem policy para
  `anon`/`authenticated`: o navegador nunca lê o banco direto.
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

## Voz local (opcional)

Ouvir (faster-whisper), falar (Kokoro pt-br) e ativar dizendo "Alfred", com
microfone e alto-falante do próprio computador — só quando o Alfred roda
localmente com `ALFRED_VOZ=1`. Duas opções independentes na tela de conta:
entrada por voz e resposta por voz (o texto sempre aparece no chat).
Instalação, uso e licenças em [docs/VOZ.md](docs/VOZ.md).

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
