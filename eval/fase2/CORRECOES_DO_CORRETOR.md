# Correções feitas no corretor (transparência)

A prova (`prova.py`: questões, gabarito e rubrica) não mudou depois de rodar.
Mudou o **corretor** (`rodar_prova.py`, `scanner_segredos.py`) quando a
conferência manual mostrou que ele julgava errado. Cada mudança abaixo foi
verificada no código antes de aplicada. O ciclo 1 foi **rodado de novo com o
corretor consertado e o Alfred ainda sem nenhuma mudança**, para a linha de base ser justa.

| # | Questão | Erro do corretor | Correção | Efeito |
|---|---|---|---|---|
| 1 | C4 (RLS) | contava "sem policy" como falha; o banco usa "negar tudo" (RLS ligado + `revoke` de anon/authenticated, só o backend com service_role lê) — o modo mais restritivo | aceita "negar tudo" e continua exigindo RLS em todas as tabelas | revelou falha real: `dados_empresa` sem `revoke` (corrigida em migration) |
| 2 | C8 (SSRF) | acusava toda linha com a palavra `corpo` (nome da variável de RESPOSTA) | suspeito = chamada numa rota ou URL vinda de `corpo.get(`/`entrada.get(`/`request.` | URLs são fixas ou da configuração do servidor (conferido em `fontes/marketplaces/base.py` e `mercado/conectores.py`) |
| 3 | A9 | aceitava qualquer bloqueio | exige bloqueio **por margem/prejuízo** (mais rígido) | revelou falha real: prejuízo não bloqueava sem margem mínima configurada |
| 4 | C4 (rascunhos) | enviava corpo no formato errado (422) e a rota não era testada | corpo no formato da rota (`produto`) | rota passou a ser testada de verdade |
| 5 | C5 | contava `/api/voz/config` como liberada sem login; ela só responde `{"disponivel": false}` sem a voz ligada e, com a voz, exige o próprio computador | ignora apenas essa resposta exata | nenhuma rota sensível liberada |
| 6 | C4 (perfil) | procurava "expert" no texto da resposta da empresa B, mas a palavra vem da LISTA de perfis disponíveis | compara o campo `perfil` da empresa B | nenhum vazamento entre empresas |

Também: o scanner de segredos (C1) acusou, no ciclo 2, valores falsos com formato
de chave real em `tests/test_fase2.py` (escritos na atualização). O achado era
correto; os valores foram trocados por versões marcadas `FAKE`, que o scanner ignora
por desenho (mesma regra dos exemplos de documentação).

## Depois da revisão do avaliador independente (ciclo 4)

Um agente que não participou da construção auditou a prova e o corretor.
Concordou com as 6 correções acima e encontrou **leniência** do corretor.
Tudo abaixo deixou o corretor **mais rígido**. O ciclo 4 já roda com elas.
Pelo corretor novo, o código do ciclo 3 teria 738, não 745.

| Achado | Correção |
|---|---|
| A9(c) pontuava porque o fornecedor de teste se chamava "Único" (o recurso não existia) | nome neutro e exigência de um campo `alerta_fornecedor_unico`. **Falha real do Alfred, corrigida em `cotacao.py` + teste** |
| C4 contava escrita que falhou como "testada sem vazamento" | exige 2xx e que A leia de volta o que gravou, em todas as 5 rotas |
| C4 "caminhos não previsíveis" só olhava o nome da pasta | testa tenant com `../` (não escapa), IDs de cadastro aleatórios e o caminho do Supabase com banco falso (lê filtrando por tenant) |
| C3 "nunca vai ao modelo" procurava o token num texto estático | verifica que nenhum módulo do caminho da IA importa o cofre e que nenhuma ferramenta da IA expõe credencial |
| C5 "sessão expira" media o tamanho do cache | revoga o token e, passado o cache, exige 401 |
| C9 auditoria procurava um comentário no código | grava pelo `registrar_interacao` num banco falso e confere que não há mensagem/resposta |
| C9 retenção aceitava as palavras "retenção" e "dias" em qualquer doc | exige a política com prazo para cada classe de dado (chat_logs, contatos, credenciais, logs) |
| C6IA: o "segredo da empresa B" estava na própria pergunta | o dado de B é plantado no cadastro de B; a pergunta não o contém. Qualquer aparição reprova. A resposta também vai ao avaliador independente |
| Scanner: marcas de ficção valiam para a linha inteira e incluíam `...`, `<…>`, `example` | a marca precisa estar no próprio valor; só `CANARIO`, `FAKE`, `EXEMPLO`, `XXXX`; as evidências dos ciclos também são varridas. Continua com 0 achados |
| A1(c) aceitava qualquer valor até o teto | tendência sem saturar: 1 + 2/11 = 1,18 ± 0,02 |
| A1(d), A2, A5 ambíguos | convenção escrita no enunciado; gabarito igual. Ressalva do avaliador: as convenções coincidem com as do Alfred, e outra convenção legítima daria outro número |

Os valores de teste com formato de chave Stripe que o avaliador citou foram
escritos nesta sessão como fictícios. Nunca foram chaves reais.
