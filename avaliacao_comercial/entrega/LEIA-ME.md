# Alfred IA: avaliação comercial (pacote de entrega)

Data: 14/12/2026. Todos os dados de loja são **fictícios**. Não há chaves nem segredos neste pacote.

## Comece por aqui

1. `01_slides/Alfred_IA_Avaliacao_comercial.pdf`: os 12 slides em um arquivo.
2. `07_plano_agentes/plano_integrado.md`: a decisão dos três agentes (CTO, CEO e gerente financeiro) em uma página.

## O que tem em cada pasta

| Pasta | Conteúdo |
|---|---|
| `01_slides/` | 12 slides em PNG (1920×1080) e o PDF. Conteúdo igual ao deck do Figma |
| `02_graficos/` | 12 gráficos em PNG e SVG, e `LEGENDAS.md` com o que cada um mostra |
| `03_diagramas/` | Arquitetura, cobrança Stripe e roadmap de escala, em PNG e SVG, e os fontes Mermaid (`.mmd`) |
| `04_dashboard/` | `dashboard.html`: abre no navegador, sem internet |
| `05_dados/` | Os CSVs usados nos gráficos |
| `06_relatorios/` | Relatórios da avaliação comercial (`01` a `07`) e `LEIA-ME_visual.md` |
| `07_plano_agentes/` | `PROMPT.md` (o pedido feito aos agentes), os três relatórios, `plano_integrado.md`, `margens_por_patente.csv` e os scripts que refazem as contas |

## Versões no Figma

- Deck "Alfred IA: Avaliação comercial", 12 slides: https://www.figma.com/slides/fgEzVXCIhm0ryth6gHGk0e
- Quadro FigJam com os 3 diagramas: https://www.figma.com/board/v1PReJDP3Xlshth2HaORyo

Os PNG e o PDF deste pacote foram gerados localmente (HTML + Playwright, diagramas com Mermaid). O motivo: o plano Starter do Figma atingiu o limite de exportações pela API. O conteúdo é o mesmo do Figma; o desenho dos diagramas Mermaid é um pouco diferente.

## Como ler os números

- **MEDIDO / DADO:** saiu de teste, script do repositório ou fonte com data (testes de carga, backtest, preços da Vercel, Supabase e Anthropic, tarifas de marketplace, Simples Nacional).
- **HIPÓTESE:** premissa a validar (mix de canais, CMV, contagem de lojistas por patente, uso por conta, câmbio de R$ 5,50).
- As fontes da web foram lidas por **trechos de busca** e pela documentação oficial da Vercel e do Supabase. A rede da sessão bloqueou a maioria dos sites, então os preços de concorrentes e os dados de mercado precisam de conferência na página oficial. Cada relatório lista o que ficou **NÃO VERIFICADO**.

## Refazer as contas

```bash
python 07_plano_agentes/calculo_margens.py margens.csv
python 07_plano_agentes/estimativa_lojistas_por_patente.py
```
