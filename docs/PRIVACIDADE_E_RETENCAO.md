# Privacidade (LGPD): o que o Alfred guarda, por quanto tempo e como apagar

| Dado | Onde | Prazo de retenção | Observação |
|---|---|---|---|
| Conversas do chat (mensagens e respostas) | só no navegador do usuário | até o usuário limpar | o servidor não guarda o texto |
| Registro de uso do chat (`chat_logs`) | Supabase | `ALFRED_RETENCAO_MESES` (padrão 12, de 1 a 12), apagado pela rotina diária | só metadados: modo, se gerou documento, data — nunca a mensagem |
| Importações (`snapshots_importacao`) e fila de análises (`analise_jobs` + planilhas no Storage) | Supabase | mesmo prazo de `ALFRED_RETENCAO_MESES`; as planilhas saem do Storage assim que a análise termina | |
| Uso de IA (`ia_uso`) e trilha de auditoria (`audit_log`) | Supabase | não apagados pela rotina: registro de custo e de auditoria, sem dado pessoal (só o id da conta) | só inserção |
| Histórico de pedidos | Supabase | enquanto a conta existir; apagado na exclusão ou `ALFRED_DIAS_EXCLUSAO_APOS_CANCELAR` dias (padrão 30) depois do cancelamento | base da previsão (usa até 18 meses) |
| Decisões de compra (aprovado/ajustado) | Supabase | enquanto a conta existir | auditoria das decisões do comprador |
| Parâmetros, perfil, rascunhos, fornecedores (`dados_empresa`) | Supabase | enquanto a conta existir | |
| Contatos de fornecedores (nome, e-mail, telefone) | Supabase, cifrados (AES-256-GCM) | enquanto o fornecedor estiver cadastrado; apagados ao excluir o fornecedor ou a conta | dado pessoal de terceiro: usar só para cotação |
| Credenciais de integração (tokens Mercado Livre, Shopee, Upseller) | Supabase, cifradas | até o usuário revogar ou excluir a conta | nunca voltam ao navegador nem vão para a IA |
| Logs técnicos do servidor | Vercel/Cloudflare | 30 dias (padrão do provedor) | segredos mascarados automaticamente |
| Assinatura e cobrança | Stripe (e `assinaturas`) | prazo fiscal legal (5 anos) no Stripe | cartão nunca passa pelo Alfred |

## Direitos do titular

- **Acesso/portabilidade:** Conta → Exportar meus dados (`GET /api/conta/exportar`), JSON com todas as tabelas da empresa, incluindo `dados_empresa`. Credenciais saem cifradas, nunca em claro.
- **Exclusão:** Conta → Excluir conta (`POST /api/conta/excluir`, com confirmação): cancela a assinatura, apaga todas as tabelas da empresa (incluindo `dados_empresa`) e o login.
- **Fornecedor que pedir exclusão dos seus contatos:** excluir o fornecedor (`DELETE /api/fornecedores/{id}`) ou editar removendo os contatos.

## Minimização e consentimento

- Planilhas são processadas e não ficam guardadas como arquivo; só o histórico agregado de pedidos.
- Contatos de fornecedor: cadastrar só nome, e-mail e telefone comerciais; base legal: legítimo interesse/execução de contrato com o fornecedor.
- Aceite dos Termos e da Política de Privacidade no cadastro (páginas /termos e /privacidade).

## Rotina de limpeza

Diária, pelo agendador: `GET /api/interno/retencao` com `Authorization: Bearer <CRON_SECRET>` (`src/retencao.py`).

1. Assinatura com status `canceled` há mais de `ALFRED_DIAS_EXCLUSAO_APOS_CANCELAR` dias (padrão 30, de 0 a 90): apaga todas as tabelas da empresa e as planilhas no Storage; o login fica. Auditoria: `dados_excluidos` (origem `cancelamento`). Inadimplência não conta como cancelamento.
2. `chat_logs`, `snapshots_importacao` e `analise_jobs` com mais de `ALFRED_RETENCAO_MESES` meses (padrão 12, de 1 a 12): apagados. Auditoria: `retencao_aplicada`.

A exclusão pedida pelo titular (Conta → Excluir conta) também registra `dados_excluidos` (origem `pedido_do_titular`).
