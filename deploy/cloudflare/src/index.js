// Worker que encaminha toda requisição para o container do Alfred (FastAPI).
// Os segredos ficam como "secrets" do Worker e são repassados ao container
// como variáveis de ambiente. Sem SUPABASE_URL + SUPABASE_ANON_KEY o Alfred
// se recusa a subir (não existe mais modo aberto fora do computador local).
import { Container, getContainer } from "@cloudflare/containers";

const REPASSADAS = [
  "ANTHROPIC_API_KEY",
  "SUPABASE_URL",
  "SUPABASE_ANON_KEY",
  "SUPABASE_SERVICE_ROLE_KEY",
  "STRIPE_SECRET_KEY",
  "STRIPE_PRICE_ID",
  "STRIPE_WEBHOOK_SECRET",
  "ALFRED_URL_PUBLICA",
  "ALFRED_EMPRESA_RAZAO_SOCIAL",
  "ALFRED_EMPRESA_CNPJ",
  "ALFRED_EMPRESA_ENDERECO",
  "ALFRED_DPO_NOME",
  "ALFRED_DPO_EMAIL",
  "ALFRED_EMAIL_SUPORTE",
  "UPSTASH_REDIS_REST_URL",
  "UPSTASH_REDIS_REST_TOKEN",
  "ALFRED_TETO_CUSTO_IA_DIA_USD",
  "ALFRED_SEGREDO_CONTEXTO",
];

export class Alfred extends Container {
  defaultPort = 8080;
  sleepAfter = "15m";

  constructor(ctx, env) {
    super(ctx, env);
    this.envVars = Object.fromEntries(REPASSADAS.filter((k) => env[k]).map((k) => [k, env[k]]));
    // O IP real do cliente vem no cabeçalho CF-Connecting-IP (src/protecao.py).
    this.envVars.ALFRED_PROXY_CONFIAVEL = "cloudflare";
  }
}

export default {
  async fetch(request, env) {
    return getContainer(env.ALFRED, "principal").fetch(request);
  },
};
