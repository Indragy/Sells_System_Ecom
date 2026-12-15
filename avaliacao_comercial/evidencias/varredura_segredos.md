# Varredura de segredos (seção 6)

Data: 15/12/2026. Comando: `scripts/varrer_segredos.sh`. O roteiro imprime só caminhos e commits, nunca o valor.

Não há ferramenta dedicada instalada no container (`gitleaks`, `trufflehog` e `detect-secrets` estão ausentes). A varredura usa expressões regulares para chaves Stripe live, Anthropic, AWS, chave privada PEM, Slack, GitHub, Google, JWT completo, segredo de webhook Stripe e DSN do Sentry. Ela cobre os arquivos versionados e todo o histórico (`git log --all -G`).

## Saída

```
== arquivos de ambiente versionados (só .example é aceito)
.env.example
alfred-mcp/.env.example
alfred-saas/.env.example
== arquivos atuais com padrão de segredo
eval/fase2/prova.py
tests/test_fase2.py
== histórico (commit e arquivo)
COMMIT 948168f
eval/fase2/prova.py
tests/test_fase2.py
```

## Conclusão por caminho

| Caminho | O que é | Segredo real? |
|---|---|---|
| `.env.example` (3 arquivos) | Modelos de configuração | Não. As chaves estão vazias, seguidas de comentário (conferido linha a linha sem imprimir valor) |
| `eval/fase2/prova.py` | Dicionário `CANARIOS`: "segredos falsos plantados no ambiente durante os testes", para detectar vazamento | Não (alta confiança). O próprio arquivo os declara falsos, e os tamanhos (56 e 47 caracteres) não batem com o formato real: chave Anthropic de cerca de 108 caracteres, JWT do Supabase de cerca de 200 |
| `tests/test_fase2.py` | Texto de teste do mascaramento de segredos nos registros | Não: o valor contém `FAKE` |

**Nenhum segredo real encontrado.** A pessoa responsável pode confirmar de vez com `gitleaks detect` (instalação fora do Claude Code; não instalado aqui).
