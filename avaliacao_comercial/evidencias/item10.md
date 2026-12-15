# Item 10 (G9): método de previsão por SKU pelo menor erro recente

Data: 2026-12-15. Dados 100% sintéticos (semente fixa). Nenhum dado real de loja.

## O que mudou

- `src/selecao_metodo.py` (novo). Para cada SKU há 3 candidatos:
  - média das últimas 12 semanas sem dias de evento × eventos no horizonte (padrão);
  - média das últimas 4 semanas, com a mesma regra;
  - mesmo período do ano anterior, ajustado pelo nível das últimas 8 semanas.
  - O motor também pode entrar como candidato, se for passado.
  - Erro recente: em 6 datas passadas (30, 45, …, 105 dias antes de hoje), cada candidato prevê os 30 dias seguintes usando só o que sabia até ali.
  - Fica o padrão, a menos que outro candidato erre ≤ 80% do erro dele.
  - Com menos de 2 datas avaliáveis, devolve `None` e a análise segue com o motor, como antes.
- `src/analysis.py`:
  - roda o seletor depois do fator de evento;
  - o piso (média de 30 dias sem evento ou tendência) e o teto de 1,25× continuam valendo para o método escolhido;
  - registra `fatores_previsao.metodo_escolhido` e `erros_recentes`, e põe um aviso quando o método não é o motor;
  - se o seletor falhar, fica o motor e um aviso;
  - a variável `ALFRED_SELECAO_METODO=0` desliga o seletor;
  - a série de 180 dias passou a sair da série longa por fatia.
- `src/forecast.py`: `construir_series_diarias_por_sku` agora tira as linhas da matriz numpy em vez de `tabela.loc[sku]`.
- `avaliacao_comercial/backtest_previsao.py`: mede a análise do produto (`analisar_skus`) com o seletor ligado (`alfred_produto`) e desligado (`alfred_motor`) em cada checkpoint.
- `tests/test_selecao_metodo.py`: 10 testes. Cobrem:
  - série estável;
  - mudança de nível;
  - histórico curto;
  - ano anterior só com 14 meses;
  - candidato sem ver o futuro;
  - fator de evento;
  - registro na análise;
  - seletor desligado;
  - falha que mantém o motor;
  - motor como candidato.

## Critério "pronto quando": Alfred ≤ melhor baseline e viés de novembro dentro de ±10%

Comando: `cd avaliacao_comercial && python backtest_previsao.py`. A saída completa está em `logs/backtest_previsao.json`.

O backtest usa origem móvel a cada 14 dias, de 01/07 a 01/12/2026, com horizonte de 30 dias. Na tabela, WAPE e viés estão em %. Produto é a análise com o seletor; Motor é a análise sem o seletor (antes do item).

| Conjunto | Recorte | Produto WAPE | Produto viés | Motor WAPE | Motor viés | mm28 WAPE | mm28 viés | ano ant. WAPE | ano ant. viés |
|---|---|---|---|---|---|---|---|---|---|
| estável | todos | **4,0** | +1,4 | 6,0 | +2,9 | 4,3 | +0,2 | 4,4 | +0,3 |
| estável | ABC=C | **5,7** | +2,8 | 8,8 | +5,0 | 6,0 | +0,6 | 5,9 | −1,0 |
| sazonal | todos | **3,5** | +0,5 | 6,2 | +3,0 | 10,1 | −7,6 | 4,2 | −0,4 |
| sazonal | novembro (BF/Natal no horizonte) | **3,4** | **+0,6** | 4,6 | +1,5 | 29,0 | −29,0 | 3,6 | +0,6 |
| intermitente | todos | **22,7** | −0,4 | 22,8 | −3,5 | 23,9 | −0,7 | 63,0 | +3,9 |
| intermitente | SKU novo (30 dias) | 7,8 | +0,1 | 9,0 | +1,3 | **6,0** | +0,4 | — | — |
| intermitente | intermitente puro | 57,9 | −1,6 | 55,6 | −14,9 | 66,3 | −3,5 | 63,0 | +3,9 |

- Resultado: **passou**.
  - Nos 3 conjuntos, o produto ficou abaixo do melhor baseline: 4,0 contra 4,3; 3,5 contra 4,2; 22,7 contra 23,9.
  - O viés de novembro foi +0,6%, dentro de ±10%.
- Ressalvas honestas:
  - SKU novo com 30 dias de histórico: o seletor não tem datas para avaliar, então fica o motor (7,8), pior que mm28 (6,0).
  - Intermitente puro: o seletor (57,9) ficou levemente pior que o motor sem seletor (55,6), mas ainda melhor que os dois baselines.
  - São dados sintéticos. O resultado em loja real (G11) não foi verificado e depende de lojas reais (seção 7).

## Decisão de abordagem

A primeira versão também recalculava o motor em cada data passada, como 4º candidato.
- Isso dobrava o tempo da análise: no teste de 3.000 SKUs, de cerca de 3,6 s para cerca de 6 s sem cobertura.
- No backtest, o erro foi praticamente o mesmo: intermitente 22,5 com o motor candidato contra 22,7 sem ele; estável e sazonal ficaram iguais ou melhores sem ele.
- Por isso a análise não passa o motor como candidato. O código do candidato ficou em `selecao_metodo` e tem teste.

## Desempenho (sem cobertura, máquina do ambiente, medição com ruído de ±1 s)

| Cenário | Seletor desligado | Seletor ligado |
|---|---|---|
| `tests/test_performance.py` (3.000 SKUs, histórico curto) | 2,8 a 3,0 s | 2,4 a 4,0 s |
| 1.000 SKUs × 540 dias (512 mil linhas de venda) | 2,96 s | 3,58 s |

No cenário de 1.000 SKUs, o seletor escolheu: média de 12 semanas 870, média de 4 semanas 69, ano anterior 61.

O teste de desempenho (limite de 5 s) **oscila sob cobertura** nesta máquina, e isso também acontece **antes** deste item:
- com `git stash`, o código anterior mediu 5,96 s uma vez e passou noutra;
- com o item, mediu 5,11 s uma vez e passou noutra.

Sem cobertura, passa sempre. Fica registrado como risco de CI intermitente; o limite não foi alterado.

## Suíte

| Comando | Resultado |
|---|---|
| `pytest tests --cov=src --cov=api --cov-fail-under=85` | 848 passaram, 2 pulados; 1 falha intermitente de tempo (descrita acima); cobertura 90% |
| `pytest auditoria_100usuarios/test_ataques.py` | 73 passaram |
| `pytest tests/test_performance.py tests/test_selecao_metodo.py --cov=src` | 10 passaram |
| `ruff check .` e `ruff format --check src api` | ok |
