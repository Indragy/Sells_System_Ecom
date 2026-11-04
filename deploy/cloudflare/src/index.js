// Worker que encaminha toda requisição para o container do Alfred (FastAPI).
// Os segredos (ANTHROPIC_API_KEY, APP_ACCESS_CODE, SUPABASE_*) ficam como
// "secrets" do Worker e são repassados ao container como variáveis de ambiente.
import { Container, getContainer } from "@cloudflare/containers";

const REPASSADAS = ["ANTHROPIC_API_KEY", "APP_ACCESS_CODE", "SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY"];

export class Alfred extends Container {
  defaultPort = 8080;
  sleepAfter = "15m";

  constructor(ctx, env) {
    super(ctx, env);
    this.envVars = Object.fromEntries(REPASSADAS.filter((k) => env[k]).map((k) => [k, env[k]]));
  }
}

export default {
  async fetch(request, env) {
    return getContainer(env.ALFRED, "principal").fetch(request);
  },
};
