"""Item 2 (G1): o tenant_id vem só do usuário autenticado, nunca do cliente.

Varre todas as rotas da API: nenhuma recebe tenant/empresa por parâmetro
(query, formulário, corpo, cabeçalho ou caminho). O valor usado nas consultas
é sempre `usuario.tenant_id`, preenchido em src/auth.py a partir do JWT
conferido no Supabase Auth.
"""

from __future__ import annotations

import ast
import inspect
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "api"))

PROIBIDOS = ("tenant", "empresa_id", "id_empresa", "user_id", "usuario_id")


def test_nenhuma_rota_recebe_tenant_do_cliente():
    from fastapi.routing import APIRoute
    from index import app

    suspeitos = []
    for rota in app.routes:
        if not isinstance(rota, APIRoute):
            continue
        for nome in inspect.signature(rota.endpoint).parameters:
            if any(p in nome.lower() for p in PROIBIDOS):
                suspeitos.append(f"{rota.path}: {nome}")
        if any(p in rota.path.lower() for p in PROIBIDOS):
            suspeitos.append(rota.path)
    assert not suspeitos, suspeitos


def test_tenant_id_nas_rotas_so_vem_do_usuario_autenticado():
    """Em src/rotas/*.py, todo argumento `tenant_id=` e todo `.eq("tenant_id", x)`
    usam `usuario.tenant_id` (ou uma variável igual a ele), nunca um dado lido do corpo."""
    problemas = []
    for arquivo in sorted((RAIZ / "src" / "rotas").glob("*.py")):
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
        for no in ast.walk(arvore):
            if not isinstance(no, ast.Call):
                continue
            valores = [k.value for k in no.keywords if k.arg == "tenant_id"]
            if (
                isinstance(no.func, ast.Attribute)
                and no.func.attr == "eq"
                and no.args
                and isinstance(no.args[0], ast.Constant)
                and no.args[0].value == "tenant_id"
                and len(no.args) > 1
            ):
                valores.append(no.args[1])
            for valor in valores:
                texto = ast.unparse(valor)
                if texto != "usuario.tenant_id":
                    problemas.append(f"{arquivo.name}:{no.lineno}: tenant_id={texto}")
    assert not problemas, problemas
