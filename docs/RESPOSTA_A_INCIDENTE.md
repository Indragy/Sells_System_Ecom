# Plano de resposta a incidente de segurança

Vale para vazamento (ou suspeita) de chave do sistema, token de cliente ou
dado de cliente. Dono do plano: o responsável técnico do Alfred. Revisar a
cada 6 meses ou após qualquer incidente.

## 1. Detecção (minutos)

Sinais que abrem um incidente:
- alerta do scanner de segredos (`python eval/fase2/scanner_segredos.py`, CI) ou do GitHub secret scanning;
- erro/uso anormal na Anthropic, Stripe, Supabase ou Upstash (pico de custo, IP desconhecido);
- relato de cliente ("vi dado de outra empresa", "recebi cobrança estranha");
- log com `[segredo removido]` em lugar inesperado (o registro mascara segredos; o
  marcador mostra que um segredo chegou a uma mensagem de erro).

Ao detectar: abra um registro do incidente (data/hora, quem detectou, o que foi
visto) e siga para a contenção. Não apague logs: eles são evidência.

## 2. Contenção (primeira hora)

1. Se o vazamento está acontecendo agora, coloque o app em manutenção (Vercel:
   promova o último deploy seguro ou pause o projeto).
2. Bloqueie a origem (IP no firewall da Vercel/Cloudflare, usuário suspeito).
3. Identifique o escopo: qual chave, quais empresas (tenant_id), qual período.

## 3. Revogação em massa de chaves (passo a passo)

Faça TODAS, mesmo as que parecem fora do escopo; a ordem minimiza o tempo
com o sistema exposto. Depois de cada uma, atualize a variável no cofre da
Vercel (Settings → Environment Variables) e faça novo deploy.

| Chave | Onde revogar | Onde trocar |
|---|---|---|
| `ANTHROPIC_API_KEY` | console da Anthropic → API Keys → revogar; criar nova com limite de gasto | Vercel |
| `SUPABASE_SERVICE_ROLE_KEY` e `SUPABASE_ANON_KEY` | Supabase → Project Settings → API → rotacionar o JWT secret (invalida todas as sessões) | Vercel |
| `STRIPE_SECRET_KEY` e `STRIPE_WEBHOOK_SECRET` | Stripe → Developers → API keys → roll key; Webhooks → roll secret | Vercel |
| `ALFRED_SEGREDO_CONTEXTO` | gerar novo valor aleatório (≥ 32 caracteres) | Vercel (análises assinadas antigas deixam de valer: é o esperado) |
| `ALFRED_CHAVE_COFRE` | gerar nova chave; `scripts/recifrar_cofre.py` (sem `--aplicar` confere, com `--aplicar` grava; tudo ou nada) ANTES de apagar a antiga | Vercel |
| `UPSTASH_REDIS_REST_TOKEN` | Upstash → banco → rotacionar token | Vercel |
| `SENTRY_DSN` | Sentry → Client Keys → revogar | Vercel |
| Tokens de marketplace dos clientes (Mercado Livre, Shopee, Upseller) | `DELETE /api/integracoes/{servico}` para cada empresa afetada (apaga do cofre) e pedir ao cliente que revogue o app no painel do marketplace | o cliente reconecta |
| Token da Cloudflare / GitHub | painel do serviço → revogar | onde estiver configurado |

Se a chave vazou pelo repositório: revogar primeiro; reescrever o histórico do
git só depois (revogar é o que protege; apagar do histórico não basta).

### Guarda e rotação da `ALFRED_CHAVE_COFRE`

- **Perda = dado ilegível:** sem a chave, tokens de marketplace e contatos de fornecedores cifrados não voltam. Guarde uma cópia num cofre de senhas da empresa, **separada** do backup do banco (chave e banco juntos = dado exposto se os dois vazarem).
- **Rotação planejada (a cada 12 meses ou na saída de quem teve acesso):**
  1. gere a nova chave (≥ 32 caracteres aleatórios, ex.: `python -c "import secrets;print(secrets.token_urlsafe(48))"`);
  2. `ALFRED_CHAVE_COFRE_ANTIGA=… ALFRED_CHAVE_COFRE_NOVA=… python scripts/recifrar_cofre.py` (confere, não grava);
  3. modo manutenção, rode de novo com `--aplicar`, troque a variável na Vercel e publique;
  4. confira uma integração e um contato no app; só então destrua a chave antiga.
- **Rotação de emergência (vazou):** mesmos passos, sem esperar janela.

## 4. Comunicação

- **Clientes afetados:** e-mail em até 24 h após confirmar o escopo, com: o que
  aconteceu, quais dados, o que já foi feito, o que o cliente deve fazer (ex.:
  revogar o app no Mercado Livre) e o contato do encarregado (DPO).
- **ANPD:** incidente com risco ou dano relevante a titulares deve ser
  comunicado à ANPD em até 3 dias úteis (Resolução CD/ANPD nº 15/2024), pelo
  formulário do site da ANPD, e aos titulares no mesmo prazo.
- **Interno:** registro único do incidente, atualizado a cada etapa.
- Nunca comunicar chave, token ou dado de cliente em canal aberto (chat, issue pública).

## 5. Pós-incidente (até 7 dias)

1. Causa raiz escrita (o que falhou, por que não foi pego antes).
2. A falha vira teste automatizado de regressão (como na prova da Fase II, em `eval/fase2`).
3. Rodar a prova de segurança completa (`python eval/fase2/rodar_prova.py --ciclo N`) e anexar o relatório.
4. Revisar este plano.
