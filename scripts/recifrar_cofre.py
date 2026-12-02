"""Troca a chave do cofre (ALFRED_CHAVE_COFRE) sem perder dado.

Decifra TUDO o que está cifrado (credenciais de integração e contatos de
fornecedores, de todas as empresas) com a chave antiga, cifra com a nova e
confere que a nova decifra igual. Só grava se tudo der certo: qualquer
registro que a chave antiga não abre interrompe antes de gravar qualquer coisa.

Uso (as chaves vêm de variáveis de ambiente, nunca da linha de comando):

    export ALFRED_CHAVE_COFRE_ANTIGA=...   # a que está em uso
    export ALFRED_CHAVE_COFRE_NOVA=...     # a nova (≥ 32 caracteres aleatórios)
    python scripts/recifrar_cofre.py              # só confere, não grava
    python scripts/recifrar_cofre.py --aplicar    # grava

Ordem segura: (1) rodar sem --aplicar; (2) pôr o app em manutenção;
(3) rodar com --aplicar; (4) trocar ALFRED_CHAVE_COFRE na Vercel e publicar;
(5) guardar a antiga até conferir o app; depois destruí-la.
Banco: o do SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY; sem eles, os arquivos do
modo local (empresa "default", ou --tenant).
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import cofre  # noqa: E402
import dados_empresa  # noqa: E402

PREFIXO = "cofre_"
FORNECEDORES = "fornecedores_cadastro"


def registros(tenants_locais: list[str]) -> list[tuple[str, str, object]]:
    """(empresa, chave, valor) de tudo que pode ter dado cifrado."""
    client = dados_empresa._obter_client()
    linhas: list[tuple[str, str, object]] = []
    if client is not None:
        inicio, pagina = 0, 1000
        while True:
            lote = (
                client.table(dados_empresa.TABELA)
                .select("tenant_id,chave,valor")
                .range(inicio, inicio + pagina - 1)
                .execute()
                .data
                or []
            )
            linhas += [(r["tenant_id"], r["chave"], r["valor"]) for r in lote]
            if len(lote) < pagina:
                break
            inicio += pagina
    else:
        for tenant in tenants_locais:
            pasta = dados_empresa._arquivo_local(tenant, "x").parent
            for arquivo in sorted(pasta.glob("*.json")) if pasta.exists() else []:
                linhas.append((tenant, arquivo.stem, dados_empresa.ler(tenant, arquivo.stem)))
    return [(t, c, v) for t, c, v in linhas if c.startswith(PREFIXO) or c == FORNECEDORES]


def _trocar(tenant: str, rotulo: str, blob: dict, antiga: bytes, nova: bytes) -> dict:
    claro = cofre.decifrar(tenant, rotulo, blob, chave=antiga)
    novo = cofre.cifrar(tenant, rotulo, claro, chave=nova)
    if cofre.decifrar(tenant, rotulo, novo, chave=nova) != claro:  # nunca grava o que não confere
        raise RuntimeError(f"conferência falhou em {tenant}/{rotulo}")
    return novo


def recifrar(linhas, antiga: bytes, nova: bytes) -> tuple[list[tuple[str, str, object]], int]:
    """Devolve os valores novos (ainda não gravados) e quantos blobs mudaram."""
    novos, total = [], 0
    for tenant, chave, valor in linhas:
        if chave.startswith(PREFIXO) and isinstance(valor, dict) and valor.get("dados"):
            valor = {**valor, **_trocar(tenant, chave[len(PREFIXO) :], valor, antiga, nova)}
            total += 1
        elif chave == FORNECEDORES and isinstance(valor, list):
            valor = [dict(f) for f in valor]
            for f in valor:
                if f.get("contatos_cifrados"):
                    f["contatos_cifrados"] = _trocar(
                        tenant, f"contatos_{f['id']}", f["contatos_cifrados"], antiga, nova
                    )
                    total += 1
        else:
            continue
        novos.append((tenant, chave, valor))
    return novos, total


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--aplicar", action="store_true", help="grava (sem isto, só confere)")
    ap.add_argument("--tenant", action="append", default=None, help="empresas do modo local (padrão: default)")
    args = ap.parse_args(argv)
    try:
        antiga = cofre.derivar_chave(os.environ.get("ALFRED_CHAVE_COFRE_ANTIGA", ""))
        nova = cofre.derivar_chave(os.environ.get("ALFRED_CHAVE_COFRE_NOVA", ""))
    except cofre.CofreIndisponivel as exc:
        print(f"Chave inválida: {exc} (defina ALFRED_CHAVE_COFRE_ANTIGA e ALFRED_CHAVE_COFRE_NOVA)")
        return 2
    if antiga == nova:
        print("A chave nova é igual à antiga: nada a fazer.")
        return 2
    linhas = registros(args.tenant or ["default"])
    try:
        novos, total = recifrar(linhas, antiga, nova)
    except Exception as exc:  # noqa: BLE001 — qualquer falha aborta antes de gravar
        print(f"Parei sem gravar nada: {type(exc).__name__} {exc}. A chave antiga está certa?")
        return 1
    print(f"{total} registro(s) cifrado(s) em {len(novos)} documento(s) conferido(s) com a chave nova.")
    if not args.aplicar:
        print("Nada foi gravado (rode com --aplicar).")
        return 0
    for tenant, chave, valor in novos:
        dados_empresa.gravar(tenant, chave, valor)
    print("Gravado. Agora troque ALFRED_CHAVE_COFRE na Vercel pela nova e publique; guarde a antiga até conferir.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
