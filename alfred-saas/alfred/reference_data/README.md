# Dados de referência — origem: Planilha_Compras_Profissional.xlsx

Extraído manualmente de uma planilha que o Sr Silva'z enviou (12 abas,
incluindo uma aba de cálculo com 163 colunas). Só o que era dado real de
negócio foi extraído (`canais_e_taxas.json`, `parametros_exemplo.json`);
as abas que só reimplementavam em fórmula de Excel o que o Alfred já
calcula em Python (`Compras`, `Calc`) **não foram portadas** — servem
só como checklist de validação, abaixo.

A planilha original não entrou no repositório. Só os dados extraídos.

## Comparação de fórmulas (planilha vs. especificação da Fase 2)

Fórmulas lidas direto das células da aba `Compras` (não dos valores
calculados — do `=...` de verdade). Duas divergem da especificação do
prompt original do `alfred-saas` (seção 5) — **decisão do Sr Silva'z,
não resolvida aqui**:

1. **Estoque de segurança — método diferente. Resolvido — ver `CLAUDE.md`.**
   - Prompt original (seção 5.5): `z × desvio-padrão da demanda diária × √lead time`
     (estatístico, por nível de serviço da classe ABC).
   - Planilha: `MAX(0, pico_de_venda_diária_no_ano × lead_time_máx − VMD_planejamento × lead_time_normal)`
     (determinístico: pior caso de demanda no maior lead time já visto,
     menos o consumo esperado no lead time normal).
   - **Decisão**: a Fase 2 usa o estatístico como regra (o motor tem
     venda diária, não trimestral, e variar o nível de serviço por
     classe ABC é um diferencial real). O método da planilha entra como
     **fallback** só para SKU com pouco histórico (< 30 dias), sempre
     sinalizado em `avisos`. Detalhe completo em `CLAUDE.md`.

2. **MOQ do fornecedor não aparece na fórmula de sugestão de compra da
   planilha** — ela só arredonda para o múltiplo de compra (embalagem),
   não para o pedido mínimo. O prompt original pede os dois
   (seção 5.7). Ao implementar a Fase 2, não copiar a planilha aqui —
   seguir o prompt (múltiplo de embalagem **e** MOQ).

3. **Ponto de pedido e estoque alvo (máx) batem** com o prompt original
   (demanda diária × lead time + estoque de segurança; e demanda diária
   × (lead time + ciclo de revisão) + estoque de segurança). Nenhuma
   ação necessária aqui.

4. **Curva ABC bate**: a planilha usa 80% / 95% acumulado (A / B), que é
   exatamente o padrão "80/15/5" do prompt original (seção 5.3) escrito
   de outro jeito (80% + 15% = 95%).

5. **Cobertura de excesso**: a planilha usa 120 dias; o Alfred de
   produção atual (`src/analysis.py`, `LIMIAR_EXCESSO_DIAS`) usa 60 dias
   fixo no código. Isso é esperado — no `alfred-saas` esse limite é
   configurável por tenant (seção 4.1 do prompt), então os dois valores
   são só exemplos de tenants diferentes, não uma contradição a
   resolver.

## Capacidade nova que a planilha tem e o prompt original não previu

- **EOQ (Lote Econômico de Compra)**: a planilha guarda `custo de fazer
  um pedido` e `custo anual de armazenagem (%)` (aba Parâmetros) — os
  dois insumos clássicos da fórmula de Lote Econômico. O motor da Fase 2
  não inclui isso hoje. Candidato a melhoria futura (não decidido,
  não implementado).
- **Precificação, Custos Operacionais e Simulador** (abas da planilha):
  resolvem um problema diferente do que o Alfred resolve hoje
  (precificação/margem e simulação de cenário, não só reposição de
  estoque). Registrados como candidatos a fase futura em `CLAUDE.md`,
  fora do escopo das Fases 1-5 já desenhadas.
