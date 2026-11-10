# Plano de saída — se um fornecedor de tecnologia faltar

Achado 11 da auditoria de 10/11/2026: o Alfred depende de um fornecedor
único em cada camada. Para cada um: o que acontece se ele cair ou ficar caro
demais, o que já protege o cliente hoje e o que é preciso para trocar.
Estimativas de esforço são de engenharia, não promessas de prazo.

| Camada | Fornecedor hoje | Se cair agora | O que já protege | Para trocar |
|---|---|---|---|---|
| IA (redação e priorização) | Anthropic (Claude) | O Alfred continua calculando e entrega resumo + os 3 documentos sem IA, com aviso (`docs/OPERACAO.md`) | Nenhuma conta depende da IA; modelo trocável por variável (`ALFRED_MODELO_IA`); toda chamada passa por `ai_report._criar_cliente` | Escrever um cliente equivalente para o novo provedor nessa função e retestar os prompts (`src/ia_prompts.py`) com a bateria e a conferência de números. Esforço: médio |
| Login e banco | Supabase (Postgres + Auth) | Sem login o servidor não sobe (seguro, mas fora do ar); histórico e decisões indisponíveis | Dados são Postgres comum (`supabase/migrations/`); cada cliente baixa tudo em JSON (`/api/conta/exportar`) | Banco: qualquer Postgres (pg_dump/restore). Login: trocar `src/auth.py` (único ponto que valida o token). Esforço: médio |
| Cobrança | Stripe | Novas assinaturas e mudanças de plano param; quem já paga continua liberado enquanto a assinatura gravada estiver ativa | Situação da assinatura fica no nosso banco (tabela `assinaturas`), não é consultada ao Stripe a cada uso | Novo módulo no lugar de `src/assinatura.py` (checkout, portal, webhook) para outro meio (ex.: Mercado Pago, Asaas) e migração dos clientes. Esforço: alto |
| Hospedagem | Vercel (ou Cloudflare) | Fora do ar | Mesmo código roda em qualquer servidor com Python (`Dockerfile`); limite de requisições pode ficar fora da memória (Upstash/Redis) | Subir o contêiner em outro provedor e apontar o domínio. Esforço: baixo |
| Limite de requisições | Upstash (opcional) | Volta sozinho para a memória de cada instância, com aviso | Já implementado (`src/protecao.py`) | Qualquer Redis com API REST compatível. Esforço: baixo |

## O que o dono precisa manter em dia

- Exportar o banco (backup) pelo painel do Supabase pelo menos 1 vez por semana.
- Guardar fora da Vercel uma cópia das variáveis de ambiente (chaves), num cofre de senhas.
- Revisar este documento sempre que entrar um fornecedor novo.
