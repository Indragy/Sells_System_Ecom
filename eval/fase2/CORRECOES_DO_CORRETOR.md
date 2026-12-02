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
