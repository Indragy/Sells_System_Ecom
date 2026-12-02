"""Teste de isolamento entre empresas contra um Supabase DE VERDADE (branch).

Roda o código real do Alfred (dados_empresa, parâmetros, perfil, fornecedores,
cofre) com duas empresas fictícias de nome único, confere que uma nunca lê a
outra, que o banco guarda contatos e tokens cifrados, e que a chave pública
(anon) não lê nenhuma tabela direto. No fim apaga tudo o que criou.

Use SÓ numa branch do Supabase, nunca na produção. Trava: você precisa
repetir o "project ref" da URL em --confirmo-branch.

    export SUPABASE_URL=https://<ref-da-branch>.supabase.co
    export SUPABASE_SERVICE_ROLE_KEY=...   SUPABASE_ANON_KEY=...
    export ALFRED_CHAVE_COFRE=...          # chave de teste, ≥ 32 caracteres
    python eval/fase2/isolamento_supabase.py --confirmo-branch <ref-da-branch>

Saída: resumo no terminal + eval/fase2/evidencias_supabase.json (sem segredos).
Código de saída 1 se qualquer verificação falhar.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1] / "src"))

import cofre  # noqa: E402
import dados_empresa  # noqa: E402
import fornecedores  # noqa: E402
import parametros_financeiros as pf  # noqa: E402
import perfis  # noqa: E402

TABELAS = ("pedidos_historico", "snapshots_importacao", "chat_logs", "decisoes_compra", "dados_empresa", "assinaturas")
TOKEN_TESTE = "APP_USR-ISOLAMENTO-FAKE-TOKEN-000111"
EMAIL_TESTE = "contato.isolamento@exemplo.test"


def anon_get(url: str, chave_anon: str, tabela: str) -> tuple[int, str]:
    """Lê a tabela pela API REST com a chave pública (o que o navegador teria)."""
    req = urllib.request.Request(  # noqa: S310 — URL da configuração (https), nunca do usuário
        f"{url.rstrip('/')}/rest/v1/{tabela}?select=*&limit=5",
        headers={"apikey": chave_anon, "Authorization": f"Bearer {chave_anon}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:  # noqa: S310
            return r.status, r.read().decode(errors="ignore")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode(errors="ignore")


def verificar(cliente, leitor_anon) -> list[dict]:
    """Roda as verificações e SEMPRE limpa o que criou. `cliente` é o client do
    Supabase (service_role); `leitor_anon(tabela)` devolve (status, corpo)."""
    sufixo = uuid.uuid4().hex[:10]
    a, b = f"fase2-iso-{sufixo}-a", f"fase2-iso-{sufixo}-b"
    resultados: list[dict] = []

    def checar(nome: str, teste, detalhe: str = "") -> None:
        """`teste` é chamado aqui: uma exceção conta como falha (com o motivo) e o resto continua."""
        try:
            ok = bool(teste())
        except Exception as exc:  # noqa: BLE001 — falha registrada, nunca interrompe as outras verificações
            ok, detalhe = False, f"{type(exc).__name__}: {exc}"[:200]
        resultados.append({"verificacao": nome, "ok": ok, "detalhe": detalhe})

    def recusa_rascunho_de_b(fid: str) -> bool:
        try:
            fornecedores.rascunho_cotacao(b, fid, {"produto": "x", "quantidade": 1})
        except fornecedores.FornecedorInvalido:
            return True
        return False

    def bruto(tenant: str, chave: str) -> str:
        linhas = (
            cliente.table("dados_empresa").select("valor").eq("tenant_id", tenant).eq("chave", chave).execute().data
        )
        return json.dumps(linhas or [], ensure_ascii=False)

    try:
        base = pf.padrao()
        base["limites"]["caixa_minimo"] = 123456.78
        pf.salvar(a, base)
        checar("parâmetros: B não vê o de A", lambda: pf.carregar(b)["limites"]["caixa_minimo"] != 123456.78)

        perfis.salvar(a, "expert")
        checar("perfil: B não herda o de A", lambda: perfis.ler(b) == perfis.PADRAO)

        f = fornecedores.salvar_fornecedor(
            a, {"nome": "FORN-ISOLAMENTO-A", "contatos": [{"nome": "Teste", "email": EMAIL_TESTE}]}
        )
        checar("fornecedores: B não lista os de A", lambda: fornecedores.listar(b) == [])
        checar(
            "fornecedores: A lê o próprio contato",
            lambda: fornecedores.listar(a)[0]["contatos"][0]["email"] == EMAIL_TESTE,
        )
        checar("contatos cifrados no banco", lambda: EMAIL_TESTE not in bruto(a, fornecedores.CHAVE))
        checar("rascunho: B não usa fornecedor de A pelo id", lambda: recusa_rascunho_de_b(f["id"]))

        cofre.guardar_credencial(a, "mercado_livre", {"access_token": TOKEN_TESTE})
        checar("cofre: B não lê o token de A", lambda: cofre.ler_credencial(b, "mercado_livre") is None)
        checar("cofre: token cifrado no banco", lambda: TOKEN_TESTE not in bruto(a, "cofre_mercado_livre"))
        checar("cofre: resumo só mascarado", lambda: TOKEN_TESTE not in json.dumps(cofre.resumo_integracoes(a)))

        for tabela in TABELAS:
            status, corpo = leitor_anon(tabela)
            # Negado (401/403/404) ou lista vazia: a chave pública não lê nada.
            negado = status in (401, 403, 404) or (status == 200 and corpo.strip() in ("[]", ""))
            checar(f"chave pública não lê {tabela}", lambda n=negado: n, f"HTTP {status}")
    finally:
        for tenant in (a, b):
            cliente.table("dados_empresa").delete().eq("tenant_id", tenant).execute()
        sobrou = cliente.table("dados_empresa").select("chave").eq("tenant_id", a).execute().data
        checar("limpeza: nada de teste ficou no banco", lambda: not sobrou)
    return resultados


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--confirmo-branch", required=True, help="project ref da BRANCH (o que vem antes de .supabase.co)")
    args = ap.parse_args(argv)
    url = os.environ.get("SUPABASE_URL", "")
    ref = (re.match(r"https://([a-z0-9]+)\.supabase\.co", url) or [None, None])[1]
    faltam = [
        v
        for v in ("SUPABASE_URL", "SUPABASE_SERVICE_ROLE_KEY", "SUPABASE_ANON_KEY", "ALFRED_CHAVE_COFRE")
        if not os.environ.get(v)
    ]
    if faltam:
        print(f"Faltam variáveis: {', '.join(faltam)}")
        return 2
    if ref != args.confirmo_branch:
        print(f"Parei: o ref da SUPABASE_URL ({ref}) não é o que você confirmou. Use só numa branch.")
        return 2
    cliente = dados_empresa._obter_client()
    resultados = verificar(cliente, lambda t: anon_get(url, os.environ["SUPABASE_ANON_KEY"], t))
    falhas = [r for r in resultados if not r["ok"]]
    (AQUI / "evidencias_supabase.json").write_text(
        json.dumps({"projeto_ref": ref, "resultados": resultados}, ensure_ascii=False, indent=2)
    )
    for r in resultados:
        print(f"{'ok ' if r['ok'] else 'FALHOU'} {r['verificacao']} {r['detalhe']}")
    print(f"\n{len(resultados) - len(falhas)}/{len(resultados)} verificações ok.")
    return 1 if falhas else 0


if __name__ == "__main__":
    raise SystemExit(main())
