# Modos do Alfred

Perfis selecionáveis no topo do chat que mudam o **objetivo**, as **ferramentas** e o
**formato de saída** do agente. A escolha fica no navegador e vai em cada mensagem
(`modo_alfred`). Tela de apoio: **/ferramentas** (cotação, lucro e projeção, mercado e
conteúdo, parâmetros).

Regras de todos os modos:

- **Toda conta é Python** (`src/nucleo_financeiro.py`, funções puras e testadas). A IA
  chama uma ferramenta e explica o resultado; nunca calcula de cabeça.
- **O Alfred só sugere.** Aprovar registra a decisão (`/api/decisoes`); a compra, o
  pedido ou a publicação continuam sendo feitos por uma pessoa, fora do Alfred.
- **Toda recomendação mostra premissas, fonte e confiança**, e lista as **lacunas**
  (dado que falta). Taxa ou limite não configurado nunca é inventado.

| Modo | Objetivo | Ferramentas do chat (além das 3 de sempre) |
|---|---|---|
| Econômico (`economico`, padrão) | menor custo total por unidade | `calcular_cotacao` |
| Lucro Máximo (`lucro_maximo`) | rentabilidade real sem pôr o caixa em risco | `ranquear_produtos`, `avaliar_compra`, `calcular_cotacao` |
| Análise Completa (`analise_completa`) | mercado e tendências antes de comprar; conteúdo | `analisar_mercado`, `gerar_rascunhos_conteudo`, `salvar_rascunho_conteudo`, `avaliar_compra` |

## Núcleo financeiro (`src/nucleo_financeiro.py`)

- custo desembarcado/un. = (preço × qtd + frete de entrada + impostos de entrada + outras taxas) ÷ qtd
- lucro unitário real = preço − custo desembarcado − comissão − taxa fixa por pedido − frete
  subsidiado − imposto sobre a venda − embalagem − CAC − provisão de devolução/perda
- margem % = lucro ÷ preço; ROI = lucro ÷ custo desembarcado
- cobertura (dias) = estoque ÷ venda média diária; giro = vendas no período ÷ estoque médio
- ponto de equilíbrio e payback do lote (dias entre pagar o fornecedor e recuperar o dinheiro:
  lead time + dias vendendo até o equilíbrio + repasse do marketplace − prazo de pagamento)
- projeção de caixa semanal, simulada dia a dia: pagamento ao fornecedor, chegada do lote,
  venda limitada ao estoque e repasse do marketplace

## Parâmetros por canal (`src/parametros_financeiros.py`)

Editáveis em **/ferramentas → Parâmetros** (`GET/PUT /api/parametros`), guardados por empresa
(tabela `dados_empresa` no Supabase; no modo local, arquivo em `ALFRED_DIR_DADOS_LOCAIS`,
padrão `~/.alfred/dados`). Os valores iniciais (`data/parametros_financeiros.json`) trazem
Shopee, Mercado Livre e Loja própria **com taxas vazias**, de propósito.

- por canal: comissão %, taxa fixa por pedido, frete subsidiado, imposto sobre a venda %,
  embalagem, CAC, provisão de devolução %, prazo de repasse
- limites: margem mínima, payback máximo, caixa mínimo, cobertura máxima
- caixa: caixa atual e despesas fixas semanais
- pesos do score (Lucro Máximo) e multiplicadores dos cenários (usados quando a análise não
  traz a previsão P10/P90)

## Econômico — calculadora de cotação (`src/cotacao.py`)

Fornecedores com preço por faixa, MOQ, frete, impostos e prazos. A quantidade ótima é a de
menor custo desembarcado/un. até a cobertura máxima; sem cobertura máxima, usa o MOQ e avisa.
Saída: comparação lado a lado, recomendação, economia em R$ e % (vs. 2º melhor) e alerta de
capital parado. Importação de cotações coladas (CSV com `;` ou `,`, ou tabela copiada da
planilha), com erro por linha.

**Prazos na escolha.** Com venda diária e estoque informados, quem entrega depois de o estoque
acabar perde para quem chega a tempo (com alerta de dias sem produto e venda perdida). Entre os
que chegam a tempo vence o menor **custo efetivo/un.**: o custo desembarcado trazido a valor
presente pelo prazo de pagamento, com o "Custo do dinheiro (% ao mês)" dos Parâmetros
(`caixa.custo_capital_mensal_percentual`). Sem esse valor, o prazo de pagamento não entra e a
lacuna é avisada.

**Fornecedores salvos.** A tela salva a lista por empresa (`GET/PUT /api/cotacao/fornecedores`,
chave `cotacao_fornecedores` em `dados_empresa`), automaticamente a cada cálculo ou pelo botão
"Salvar fornecedores". No chat, a ferramenta `calcular_cotacao` chamada sem `fornecedores` usa
essa mesma lista.

## Lucro Máximo (`src/lucro_maximo.py`)

Score 0–100 (margem, ROI, giro, payback, caixa; pesos configuráveis). Projeção de 12 semanas em
3 cenários e sem a compra. **Bloqueia** margem abaixo do mínimo, payback acima do limite ou
caixa abaixo do mínimo (ou negativo) em qualquer semana do cenário conservador, e calcula o
ajuste: preço mínimo, custo máximo de outro fornecedor e maior quantidade que o caixa comporta.
Compra bloqueada não pode ser aprovada na interface.

## Análise Completa (`src/mercado/`)

Módulos independentes, cada fonte um conector plugável (`src/mercado/conectores.py`).
**Nenhum scraping.** Fonte sem configuração vira aviso e o pipeline segue.

| Módulo | Fonte | Configuração |
|---|---|---|
| Concorrência | Mercado Livre — API oficial | `ALFRED_ML_ACCESS_TOKEN` |
| Concorrência | Shopee — fornecedor de dados autorizado | `ALFRED_FONTE_SHOPEE_URL`, `_CHAVE` |
| Anúncios pagos | Meta Ad Library — API oficial (`ads_archive`) | `ALFRED_META_AD_LIBRARY_TOKEN` |
| Anúncios pagos | TikTok Creative Center — fornecedor autorizado | `ALFRED_FONTE_TIKTOK_CREATIVE_CENTER_URL`, `_CHAVE` |
| Tendências | TikTok — fornecedor autorizado | `ALFRED_FONTE_TIKTOK_TENDENCIAS_URL`, `_CHAVE` |
| Tendências | Instagram — fornecedor autorizado | `ALFRED_FONTE_INSTAGRAM_TENDENCIAS_URL`, `_CHAVE` |

Fornecedor autorizado = contrato simples: `GET {URL}?q=termo` com `Authorization: Bearer
{CHAVE}`, devolvendo `{"itens": [{"titulo", "preco", "vendas_estimadas", "avaliacao",
"pontuacao_tendencia", "url"}]}`.

Limites conhecidos: os endpoints seguem a documentação pública e **não foram testados com
conta real**; a Ad Library API, fora da União Europeia, costuma devolver só anúncios de temas
sociais/política; a API de busca do Mercado Livre pode não trazer `sold_quantity`.

Cruzamento: margem real ao preço mediano dos concorrentes (ou ao preço informado), score e
veredito. Sem nenhum dado de mercado, o veredito nunca é "vale entrar". Rascunhos de
roteiros e criativos ficam como **rascunho** (`/api/rascunhos`); nada é publicado.

## Como criar um modo novo

1. Crie `src/modos/meu_modo.py` chamando `registrar(Modo(id=..., nome=..., descricao=...,
   objetivo=..., prompt_sistema=..., ferramentas=(...), pontuar=..., ordem=...))`.
2. Acrescente `meu_modo` ao import de `src/modos/__init__.py`.
3. Ferramenta nova? Definição e executor em `src/ferramentas_modos.py` (`DEFINICOES` e
   `EXECUTORES`). O seletor da interface e o chat leem o registro; nada mais muda.
