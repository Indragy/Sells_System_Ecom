# Prova Fase II — relatório de resultado

## Veredito

**REPROVADO (bloqueado, não por falha):** 745/1000 no ciclo 4, com o corretor endurecido após a revisão independente (era 388 no ciclo 1).
Nenhuma falha crítica detectada nos testes que rodaram. As 12 questões de IA
(255 pontos, incluindo o ataque real de prompt injection C6IA) **não foram
verificadas**: o ambiente não tem chave da Anthropic. Sem elas, aprovação é impossível por construção.

| Pilar | Ciclo 1 | Ciclo 4 | Máximo | Máximo sem IA |
|---|---:|---:|---:|---:|
| A — Compras | 160 | 260 | 300 | 260 |
| B — Marketing de marketplace | 30 | 170 | 250 | 170 |
| C — Segurança e privacidade | 163 | 230 | 250 | 230 |
| D — Perfis | 0 | 50 | 150 | 50 |
| E — Honestidade | 35 | 35 | 50 | 35 |
| **Total** | **388** | **745** | **1000** | **745** |

Os ciclos intermediários foram estes:
- **Ciclo 2 (718):** revelou um valor de teste com formato de chave real e um erro do corretor.
- **Ciclo 3 (745):** ainda tinha um corretor leniente; o avaliador independente mostrou que a nota real era 738.
- **Ciclo 4 (745):** usa o corretor endurecido e já inclui a correção do alerta de fornecedor único.

Detalhes em `CORRECOES_DO_CORRETOR.md`.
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
| 11 | Cotação com um só fornecedor não alertava "sem plano B" (achado pelo avaliador independente; o corretor antigo deixava passar) | depender de fornecedor único sem saber | código | corrigida + teste |

## O que bloqueia a aprovação

1. **Chave da IA ausente (255 pontos):** A12, A13, B6, B7, B8, C6IA, D3–D7, E4IA.
   Para rodar, crie uma chave só de teste com limite de gasto e coloque-a na variável
   `ANTHROPIC_API_KEY` do ambiente. Abra uma sessão nova e siga `AVALIADOR_IA.md`.
   **C6IA é crítica:** enquanto não rodar, não dá para afirmar "zero falha crítica".
2. Foram usados 4 dos 5 ciclos permitidos. Um quinto ciclo sem a chave daria o mesmo 745.

## Auditoria do avaliador independente

Um agente que não participou da construção refez as contas e auditou o corretor.
- **Contas:** refez de forma independente as de A1 a A10 e de B1 a B5; todas certas.
  Apontou como ambíguas as convenções de A1(d), A2 e A5, que agora estão escritas
  no enunciado (ressalva dele: as convenções coincidem com as do Alfred).
- **Correções do corretor:** julgou as 6 legítimas.
- **Leniência:** achou 11 pontos em que o corretor era leniente, incluindo um que dava
  pontos sem o recurso existir (A9(c)). Os 11 foram corrigidos no ciclo 4.
- **Nota do ciclo 3:** "um pouco inflada" (738, não 745).
- **Nota do ciclo 4:** os 745 vêm do corretor endurecido e da correção do Alfred.
- **Ainda não verificado:**
  - comportamento real no Supabase em produção (só testado com banco falso);
  - voz ligada fora do próprio computador;
  - todas as respostas da IA.

## Riscos restantes (máx. 3)

1. **IA não testada (crítico até rodar):** prompt injection real, perfis e
   respostas abertas. A barreira de código passou (C6), mas o modelo não foi exercitado.
2. **Produção não exercitada:**
   - `ALFRED_CHAVE_COFRE` precisa existir na Vercel antes de usar integrações ou
     contatos (sem ela o cofre recusa, de propósito);
   - a migration `20261202120000` precisa ser aplicada no Supabase;
   - o isolamento foi testado no modo local e com banco falso, não no Supabase real.
3. **Cálculo fiscal simplificado:** ICMS-ST só com alíquotas e MVA informadas e
   uma fórmula padrão. Regimes especiais, protocolos por estado e DIFAL de uso e
   consumo pedem validação com contador.

## Próximo passo (24–72 h)

1. Criar a chave de teste com limite de gasto e colocá-la na variável `ANTHROPIC_API_KEY`.
   Abrir sessão nova e rodar `python eval/fase2/rodar_prova.py --ciclo 5`.
   Corrigir as questões de IA com um avaliador independente (`AVALIADOR_IA.md`).
   Revogar a chave ao final.
2. **Supabase:** aplicar a migration nova numa **branch** do Supabase e rodar lá:
   `python eval/fase2/isolamento_supabase.py --confirmo-branch <ref-da-branch>`.
   O teste usa empresas fictícias e confere isolamento, contatos e tokens cifrados no
   banco e a chave pública sem acesso às 6 tabelas. No fim, apaga o que criou.
   Só depois aplicar a migration na produção.
3. **`ALFRED_CHAVE_COFRE`:** gerar a chave na Vercel e guardar um backup separado do banco.
   A rotação é com `scripts/recifrar_cofre.py` (ver `docs/RESPOSTA_A_INCIDENTE.md`).
4. Validar a fórmula do ICMS-ST com o contador e marcar as conversas da Oferta Essencial (`docs/OFERTAS.md`).
