// Função serverless da Vercel. O código vem compilado de src/ (npm run build → dist/).
import { tratarRequisicaoMcp } from "../dist/http.js";

export default async function handler(req, res) {
  await tratarRequisicaoMcp(req, res, req.body);
}
