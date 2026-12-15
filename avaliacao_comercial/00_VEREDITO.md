# INAPTO para comercializar: nota geral 37/100 (antes 33)

Reavaliação de 15/12/2026, depois dos itens 0 a 11 e do G8 (branch `feat/alfred-pronto`). A versão de 07/12 está no histórico do git.

| Pilar | Nota |
|---|---|
| Aprendizado | 3/10 |
| Orquestração | 6/10 |
| Memória | 5/10 |
| Conhecimento | 5/10 |

- **Pilares:** as notas não foram reavaliadas no item 12, que pede só os portões. Para reavaliar, refazer a análise de `01_analise_4_pilares.md`.
- **Fórmula da nota geral:** média dos pilares (4,75/10) × 70% + portões que passaram (2 de 15) × 30% = 33,25 + 4,0 = **37**.
- **Portões que passaram:** G4 (custo de IA, no ambiente substituto) e G9 (previsão, em dados sintéticos).
- **Bloqueantes:** dos 7, 2 passaram, 2 não foram verificados e 3 falharam. Detalhe em `02_portoes_aptidao.md`.
- **Piloto controlado:** ainda não. O que falta é ambiente de teste (G1, G3), dados legais da empresa (G8) e lojas reais (G11), não código.

## O que mudou desde 07/12

1. **Custo de IA com teto real (G4):** reserva atômica no Redis antes da chamada, teto mensal de 20% do preço do plano, cotas por plano, disjuntor global e falha fechada sem Redis. O teste de carga com 3.000 contas abriu o disjuntor de verdade, sem erro.
2. **Previsão não perde mais para a média móvel nos dados sintéticos (G9):** o método é escolhido por SKU pelo menor erro recente, e o viés de novembro é +0,6%, contra −29% antes. O método e o erro aparecem para o usuário.
3. **Cobrança completa no código (G3):** plano só pelo webhook, inadimplência bloqueada na hora, reconciliação diária.
4. **Operação:**
   - fila de análises com upload direto ao Storage, já usada pela tela;
   - roteamento Haiku/Sonnet;
   - banco com consultas em SQL e lote;
   - trilha de auditoria;
   - alertas;
   - retenção e exclusão ao cancelar (LGPD).
5. **Carga (G5):** 0 erro 5xx em mais de 6.500 pedidos e análise de 1.000 SKUs em 33 s pela fila. O chat com contexto grande ainda passa de 3 s quando 30 conversas abrem ao mesmo tempo nesta máquina.

## 5 maiores bloqueios

1. **Sem ambiente de teste real (G1, G2, G3):** não há preview na Vercel, branch do Supabase, Upstash de teste nem Stripe em modo teste. Tudo foi provado num substituto local.
2. **Zero evidência com loja real (G11):** todo resultado, inclusive o ganho da previsão, vem de dados sintéticos.
3. **LGPD sem controlador (G8):** faltam razão social, CNPJ, DPO e DPAs. O código está pronto.
4. **Latência do chat com loja grande, não verificada no ambiente real (G5):**
   - neste container, com 30 conversas simultâneas, o p95 ficou em 8 a 11 s;
   - o servidor gasta 0,1 a 0,7 s por mensagem e o resto é fila;
   - o tempo da Anthropic até o 1º token não foi medido.
5. **Custo real por mensagem não verificado (G12):** o divisor de tokens é hipótese. Medido com ele: US$ 0,026 a 0,049 por mensagem Sonnet, contra US$ 0,069 estimado.

O alerta de negócio continua (G14): o UpSeller já tem sugestão de compra.

## 5 maiores forças

1. **Falha fechada em tudo que custa ou cobra:**
   - sem Redis, não há IA;
   - price desconhecido vira Recruta;
   - contexto adulterado é descartado;
   - disjuntor global.
2. **A IA não inventa número.** O validador confere frase a frase, e ficou rápido o bastante para loja de 1.000 SKUs (82 ms por mensagem).
3. **Isolamento por empresa:** RLS por `app_metadata` e 73 ataques no CI.
4. **Regra de reposição correta e previsão que escolhe o melhor método por SKU.**
5. **Suíte grande e estável:** 879 testes, cobertura de 90%. A varredura de segredos não encontrou nenhum real (`evidencias/varredura_segredos.md`).

## Caminho

O que falta para o piloto está em `PENDENCIAS_HUMANAS.md`, e quase tudo é ação do fundador:

- criar o ambiente de teste e as chaves de teste;
- preencher os dados da empresa e do DPO;
- escolher 1 a 3 lojas.

Com isso pronto, os roteiros já escritos (`rodar.py`, ataques, aceite do roteador, roteiro do Stripe) rodam no ambiente real.
