# Agente de Compras (MVP)

Agente de IA para o setor de compras de um e-commerce que vende no Mercado
Livre e na Shopee, com estoque compartilhado entre os dois canais e compra
de múltiplos fornecedores.

O sistema analisa vendas, estoque e fornecedores e gera um **relatório em
markdown** com sugestões de compra por SKU. **O sistema nunca compra
sozinho** — ele apenas recomenda; a decisão final é sempre de uma pessoa.

Todos os cálculos numéricos (velocidade de venda, cobertura de estoque,
ponto de pedido, quantidade sugerida, margem por fornecedor) são feitos em
Python puro com pandas (`src/analysis.py`). O papel da IA (`src/ai_report.py`)
é apenas priorizar, justificar e redigir o relatório final — o prompt
enviado ao modelo deixa isso explícito e proíbe recalcular qualquer número.

## Estrutura do projeto

```
/data           vendas.csv, estoque.csv, fornecedores.csv (dados fictícios)
/scripts        generate_data.py — gera os dados fictícios de forma reprodutível
/src
  ingest.py     lê e valida as 3 planilhas (colunas obrigatórias e tipos)
  analysis.py   calcula velocidade, cobertura, ponto de pedido, qtd sugerida, margem
  ai_report.py  monta o payload JSON e chama a API da Anthropic (ou gera mock)
  main.py       CLI que roda o pipeline completo
/tests          testes pytest para analysis.py
/output         relatórios gerados (relatorio_compras_<data>.md)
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

Os testes cobrem os principais casos de `analysis.py`: SKU sem vendas
recentes, SKU com estoque zerado, SKU com múltiplos fornecedores e SKU com
estoque suficiente para os próximos 60 dias.

## Visualizar via web (Vercel), sem terminal

Além da CLI, o projeto expõe o mesmo pipeline como uma API + página web,
prontas para deploy no [Vercel](https://vercel.com):

```
/api/index.py     API FastAPI (endpoint GET /api/report) que roda o mesmo
                   pipeline de src/main.py e devolve o markdown gerado
/public/index.html Página estática com um botão "Gerar relatório" que
                    chama a API e renderiza o markdown na tela
vercel.json         Configuração de build/rotas (função Python + estáticos)
```

**Passo a passo para publicar:**

1. Faça login em [vercel.com](https://vercel.com) e clique em "Add New… →
   Project".
2. Importe este repositório do GitHub (`Indragy/sells_system_ecom`).
3. O Vercel detecta o `vercel.json` automaticamente — não é necessário
   configurar build command nem output directory.
4. (Opcional) Em **Project Settings → Environment Variables**, adicione
   `ANTHROPIC_API_KEY` para que o relatório seja redigido pela IA. Sem essa
   variável, a API roda em modo mock (sem custo).
5. Clique em **Deploy**. A cada novo push na branch conectada, o Vercel
   republica automaticamente.

Depois de publicado, abra a URL do projeto e clique em "Gerar relatório" —
o pipeline roda sob demanda (a cada clique), sem precisar de terminal.

**Testar localmente antes do deploy:**

```bash
pip install -r requirements.txt
uvicorn api.index:app --reload
# abra http://127.0.0.1:8000 (sirva public/index.html com um servidor
# estático simples, ex: `python -m http.server 5500 -d public`, e ajuste
# a chamada fetch para http://127.0.0.1:8000/api/report se testar assim)
```

> Nota: como cada clique em "Gerar relatório" executa o pipeline por
> completo, se `ANTHROPIC_API_KEY` estiver configurada na Vercel, cada
> clique também gera uma chamada real (e paga) à API da Anthropic.

## Estrutura do relatório gerado

O markdown final sempre tem estas seções:

1. **Resumo Executivo** — visão geral do estado das compras.
2. **Lista Priorizada de Compras** — tabela com SKU, produto, quantidade
   sugerida, fornecedor recomendado, custo estimado, urgência e justificativa.
3. **Alertas de Risco** — SKUs com risco de ruptura antes da chegada de um
   novo pedido.
4. **Itens sem Ação Necessária** — SKUs saudáveis, com excesso de estoque
   ou sem giro recente.
