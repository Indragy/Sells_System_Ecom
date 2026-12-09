# Avaliação comercial do Alfred em gráficos

Gerado em 09/12/2026 a partir dos relatórios de `avaliacao_comercial/` (avaliação de 07/12/2026, commit 68f317d).
As mudanças de 09/12 (prompt só com resumo, teto de IA por plano) **não foram reavaliadas**; o rodapé de cada gráfico avisa isso.
Nenhum código do produto foi alterado. Nenhum dado real de cliente, nenhuma chave real.

## Arquivos

| Caminho | O que é |
|---|---|
| `dados/*.csv` | Todo número dos gráficos. Cada linha tem a coluna `origem` (MEDIDO, LIDO, SIMULADO, HIPOTESE ou NAO_VERIFICADO) e a `fonte`. |
| `graficos/NN_*.svg` e `.png` | Os 12 gráficos (PNG em 2x). Legenda de cada um em `graficos/LEGENDAS.md`. |
| `dashboard.html` | Painel interativo: 5 indicadores, os 12 gráficos com dica ao passar o mouse e a tabela de dados de cada um. Abre no navegador, sem internet. |
| `gerar_dados.py` | Lê os relatórios e logs e grava `dados/`. |
| `gerar_graficos.py` | Desenha os SVGs, o dashboard e as legendas, em Python puro. |
| `exportar_png.js` | Converte SVG em PNG com o Chromium (Playwright) já instalado. |
| `carga/` | Teste de carga refeito em 09/12 com a IA simulada (servidor stub de 6 s): `rodar_carga.sh`, `servidor.py`, resultado em `carga_medida.jsonl`. |

Para refazer tudo:

```bash
cd avaliacao_comercial/visual && python gerar_dados.py && python gerar_graficos.py && node exportar_png.js
```

## Figma (privado, no seu rascunho; nada foi compartilhado)

- Slides, 12 slides: https://www.figma.com/slides/fgEzVXCIhm0ryth6gHGk0e
- FigJam, 3 quadros (arquitetura com pontos de falha, cobrança Stripe, roadmap de escala): https://www.figma.com/board/v1PReJDP3Xlshth2HaORyo

Os slides usam os PNGs desta pasta. Se os gráficos mudarem, é preciso reenviar as imagens.
A página opcional de dashboard (C) não foi feita no Figma: os 5 indicadores estão no slide 1 e em `dashboard.html`.

## MEDIDO, LIDO e HIPÓTESE

- **MEDIDO**: backtest da previsão (sobre dados sintéticos) e teste de carga (local, IA simulada). Desenhado em traço sólido.
- **LIDO**: números tirados dos relatórios (notas dos pilares, status dos portões, tetos de IA, faixas de infraestrutura). Sólido.
- **HIPÓTESE / SIMULADO**: meta 7 dos pilares, notas dos subcritérios (FUNCIONA=10, PARCIAL=5, falha=0), uso de IA por plano, custo por mensagem, câmbio, mistura de planos, projeção de assinantes, gargalos acima de 100 assinantes, notas dos riscos, datas do roadmap. Desenhado hachurado ou tracejado.
- **NÃO VERIFICADO**: aparece como espaço vazio com o texto "não verificado".

## O que não deu para verificar

- Custo real de IA: não há chave de API de teste nesta sessão; o custo por chamada e por análise está vazio.
- Vercel, Supabase e Stripe reais: nada rodou contra eles (G1, G2, G3).
- Lojas reais: o backtest usa dados sintéticos (G11).
- Funil de ativação: nenhuma taxa medida; só as etapas foram lidas no código.
- Preço de concorrentes e qualquer dado de mercado: não usados.

## Avisos

- `02_portoes_aptidao.md` marca **7** portões como bloqueantes na tabela (G1, G2, G3, G4, G8, G9, G11), mas o texto cita **8**. Os gráficos usam a tabela.
- No teste de carga local não há limite de tempo, por isso o erro fica em 0%. Na Vercel, todo pedido acima de 60 s viraria erro. Com 1 processo, p50, p95 e p99 saem iguais porque os pedidos esperam em fila e terminam juntos.
- matplotlib e plotly não estão instalados e não instalei nada: os gráficos são SVG escritos à mão. Se quiser outra biblioteca, o comando seria `pip install matplotlib`.
- Para enviar os PNGs ao Figma, o host `mcp.figma.com` foi liberado na rede do seu ambiente "Claude APP Mobile".
