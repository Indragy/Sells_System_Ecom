# Privacidade (LGPD): o que o Alfred guarda, por quanto tempo e como apagar

| Dado | Onde | Prazo de retenção | Observação |
|---|---|---|---|
| Conversas do chat (mensagens e respostas) | só no navegador do usuário | até o usuário limpar | o servidor não guarda o texto |
| Registro de uso do chat (`chat_logs`) | Supabase | 12 meses, depois apagar | só metadados: modo, se gerou documento, data — nunca a mensagem |
| Histórico de pedidos e snapshots de importação | Supabase | enquanto a conta existir; apagados na exclusão | base da previsão |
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

Mensal: apagar `chat_logs` com mais de 12 meses (`delete from chat_logs where criado_em < now() - interval '12 months'`).
