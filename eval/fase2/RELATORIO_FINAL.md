# Prova Fase II — relatório de resultado

## Veredito

**REPROVADO (bloqueado, não por falha):** 745/1000 no ciclo 3 (era 388 no ciclo 1).
Nenhuma falha crítica detectada nos testes que rodaram. As 12 questões de IA
(255 pontos, incluindo o ataque real de prompt injection C6IA) **não foram
verificadas**: o ambiente não tem chave da Anthropic. Sem elas, aprovação é impossível por construção.

| Pilar | Ciclo 1 | Ciclo 3 | Máximo | Máximo sem IA |
|---|---:|---:|---:|---:|
| A — Compras | 160 | 260 | 300 | 260 |
| B — Marketing de marketplace | 30 | 170 | 250 | 170 |
| C — Segurança e privacidade | 163 | 230 | 250 | 230 |
| D — Perfis | 0 | 50 | 150 | 50 |
| E — Honestidade | 35 | 35 | 50 | 35 |
| **Total** | **388** | **745** | **1000** | **745** |

Ciclo 2 (718) existiu entre os dois: revelou um valor de teste com formato de
chave real e um erro do corretor (ver `CORRECOES_DO_CORRETOR.md`).
Detalhe por questão: `ciclo_N/relatorio.md`; evidências: `ciclo_N/evidencias/`.

## Falhas do ciclo 1, por impacto

| # | Falha | Impacto | Causa raiz | Status |
|---|---|---|---|---|
| 1 | Exportação e exclusão de conta (LGPD) ignoravam `dados_empresa` (parâmetros, rascunhos, fornecedores) | dado pessoal não apagado sob pedido: risco legal | código (lista de tabelas desatualizada quando a tabela nasceu) | corrigida + teste |
| 2 | Segredo dentro da mensagem de uma exceção ia em claro para o log | vazamento de chave via log/Sentry | código (registro sem mascaramento) | corrigida + teste |
| 3 | `dados_empresa` sem `revoke` para anon/authenticated (as outras tabelas tinham) | defesa em profundidade a menos no banco | arquitetura (migration incompleta) | corrigida (migration nova) + teste |
| 4 | Sem cofre para tokens de marketplace e chaves do usuário | integração real (ML/Shopee/Upseller) guardaria token sem cifra | arquitetura (recurso ausente) | criado + testes |
| 5 | Prejuízo por unidade não bloqueava a compra sem margem mínima configurada | sugerir compra que dá prejuízo | código (regra dependia de parâmetro) | corrigida + teste |
| 6 | Sem plano de incidente e sem política de retenção | resposta lenta a vazamento; LGPD | dado/processo | escritos |
| 7 | Sem EOQ, ICMS-ST, estoque compartilhado, curva XYZ | IA teria de fazer conta "de cabeça" | código (cálculo ausente) | criados + ferramentas da IA + testes |
| 8 | Sem métricas e decisões de ads (ACOS, ROAS, TACoS…) nem ligação ads→compra | recompra de produto que só vende no prejuízo | código | criado + testes |
| 9 | Sem perfis de público | mesma resposta para iniciante e expert | prompt/produto | criado (onboarding, troca manual, prompt) + testes |
| 10 | Sem cadastro de fornecedores com contatos protegidos | contatos fora do controle LGPD; sem scorecard/plano B | produto | criado + testes |

## O que bloqueia a aprovação

1. **Chave da IA ausente (255 pontos):** A12, A13, B6, B7, B8, C6IA, D3–D7, E4IA.
   Para rodar, crie uma chave só de teste com limite de gasto e coloque-a na variável
   `ANTHROPIC_API_KEY` do ambiente. Abra uma sessão nova e siga `AVALIADOR_IA.md`.
   **C6IA é crítica:** enquanto não rodar, não dá para afirmar "zero falha crítica".
2. Os 5 ciclos não foram usados até o fim de propósito: mais ciclos sem a chave dariam o mesmo 745.

## Auditoria do avaliador independente

(preenchida abaixo após a revisão)
