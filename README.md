# Alfred: agente de IA para compras de e-commerce

O **Alfred** é um assistente de compras para lojas online que vendem em vários
canais (Mercado Livre, Shopee, Amazon, TikTok Shop e site próprio). O lojista
envia três planilhas (vendas, estoque e fornecedores) e conversa com o Alfred
em português. Ele responde **o que comprar, de quem, quanto e quando**,
mostra os SKUs que vão faltar e onde há dinheiro parado em estoque, e explica
cada número.

**O Alfred nunca compra sozinho.** Ele recomenda, e a decisão é sempre de uma
pessoa (aceitar, ajustar, recusar ou adiar cada item).

![Página inicial do Alfred](docs/portfolio/01_inicio.png)

## Como funciona

![Conversa com o Alfred e o impacto financeiro do plano de compras](docs/portfolio/02_plano_de_compras.png)

![Prioridades por SKU, com cobertura, sugestão de compra e fornecedor](docs/portfolio/03_prioridades_por_sku.png)

*Capturas da interface rodando localmente com dados fictícios e a IA desligada.*

1. **Leitura das planilhas:** aceita CSV, XLSX, XLS e ZIP. Reconhece a
   planilha pelo conteúdo e valida linha por linha, avisando o que foi
   recusado e por quê.
2. **Cálculo determinístico em Python:** venda média, previsão de demanda,
   cobertura em dias, estoque de segurança, ponto de pedido, lote mínimo e
   múltiplo de caixa, escolha de fornecedor por custo total e capital
   imobilizado. Nenhuma conta é feita pela IA.
3. **IA só para explicar e priorizar:** o modelo da Anthropic redige a
   resposta e responde às perguntas. Cada número, data e SKU que ele escreve
   é conferido contra os dados calculados antes de aparecer. Se não bater, o
   Alfred mostra a versão calculada.
4. **Relatórios para baixar:** plano de compras, análise de vendas e de
   estoque em HTML, PDF, XLSX e CSV.

## Destaques técnicos

- **Fronteira clara entre código e IA:** a IA não inventa números. Um
  validador confere frase a frase o texto gerado (`src/validador_ia.py`).
- **Multiempresa com isolamento entre lojas:** cada empresa só vê os próprios
  dados, com testes de ataque dedicados (`auditoria_100usuarios/`).
- **Custo de IA sob controle:** teto diário por empresa e um teto global que
  bloqueia a IA quando estoura. Na dúvida, bloqueia em vez de liberar. Sem a
  IA, o Alfred continua entregando o plano só com as contas.
- **Análises grandes em fila:** planilhas maiores vão direto para o
  armazenamento e são processadas em segundo plano, com o progresso na tela.
- **Assinatura com Stripe, login com Supabase e LGPD:** exclusão de conta e
  retenção de dados configurável.
- **Qualidade:** 883 testes automatizados (pytest) com 90% de cobertura,
  73 testes de ataque e teste de carga com 3.000 contas sintéticas.

## Tecnologias

| Camada | Ferramentas |
|---|---|
| Backend | Python, FastAPI, pandas, NumPy |
| IA | API da Anthropic (Claude), com conferência dos números gerados |
| Banco, login e armazenamento | Supabase (Postgres) |
| Fila e limites de uso | Upstash Redis |
| Pagamentos | Stripe |
| Hospedagem | Vercel (funções Python e agendamentos) |
| Frontend | HTML, CSS e JavaScript, instalável como PWA |
| Testes | pytest, Playwright e ruff |

## Rodar localmente

Requisitos: Python 3.12 ou mais novo.

```bash
pip install -r requirements.txt
```

```bash
ALFRED_MODO_LOCAL=1 python -m uvicorn api.index:app --port 8000
```

Abra `http://localhost:8000/app` e envie os arquivos de exemplo da pasta
`data/` (todos fictícios). Sem a variável `ANTHROPIC_API_KEY`, o Alfred
funciona só com as contas, sem IA.

## Situação do projeto

Em desenvolvimento e validação. Ainda não está à venda. A avaliação comercial
e o que falta para o lançamento estão em `avaliacao_comercial/`.

## Documentação

- Guia técnico completo (instalação, estrutura, segurança): [docs/TECNICO.md](docs/TECNICO.md)
- Operação e resposta a falhas: [docs/OPERACAO.md](docs/OPERACAO.md)
- Privacidade e retenção de dados: [docs/PRIVACIDADE_E_RETENCAO.md](docs/PRIVACIDADE_E_RETENCAO.md)
- Decisões de arquitetura: [docs/adr/](docs/adr/)

## Licença

Código proprietário, todos os direitos reservados. O repositório é público
só para consulta. Veja [LICENSE](LICENSE).
