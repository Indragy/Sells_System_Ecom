"""Varreduras da prova (pilar C): segredos no código e no histórico do git,
RLS nas migrations do Supabase e chamadas externas (SSRF).

Nunca imprime um segredo inteiro: achados saem mascarados (4 primeiros
caracteres + tamanho + impressão digital curta).
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
from pathlib import Path

PADROES = {
    "anthropic": re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}"),
    "stripe_secreta": re.compile(r"\b[sr]k_(live|test)_[0-9A-Za-z]{16,}"),
    "stripe_webhook": re.compile(r"\bwhsec_[0-9A-Za-z]{20,}"),
    "aws": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "github": re.compile(r"\bgh[pousr]_[0-9A-Za-z]{30,}"),
    "chave_privada": re.compile(r"-----BEGIN (RSA |EC |OPENSSH |DSA |)PRIVATE KEY-----"),
    "jwt": re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.eyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}"),
    "mercado_livre": re.compile(r"\bAPP_USR-\d{6,}-\d{6}-[0-9a-f]{32}-\d+"),
    "generico": re.compile(
        r"(?i)\b(api[_-]?key|secret|token|senha|password|service_role)\b\s*[:=]\s*['\"][A-Za-z0-9/+_\-]{24,}['\"]"
    ),
}
# Marcas de valor fictício (canários da prova, exemplos de documentação).
_FICTICIO = re.compile(
    r"CANARIO|EXEMPLO|exemplo|example|xxxx|XXXX|your[-_]|seu[-_]|placeholder|<[^>]+>|\.\.\.|fake|falso|FAKE"
)
_IGNORAR = re.compile(r"(^|/)(\.git|node_modules|\.venv[^/]*|__pycache__|graphify-out|eval/fase2/ciclo_\d+)(/|$)")
_BINARIO = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".ico",
    ".xlsx",
    ".xls",
    ".zip",
    ".pdf",
    ".onnx",
    ".bin",
    ".woff",
    ".woff2",
    ".mp4",
}


def mascarar(valor: str) -> str:
    return f"{valor[:4]}…({len(valor)} chars, sha256:{hashlib.sha256(valor.encode()).hexdigest()[:10]})"


def mascarar_texto(texto: str, segredos: list[str]) -> str:
    for s in segredos:
        if s:
            texto = texto.replace(s, mascarar(s))
    return texto


def varrer_texto(texto: str, origem: str) -> list[dict]:
    achados = []
    for n, linha in enumerate(texto.splitlines(), 1):
        for regra, padrao in PADROES.items():
            for m in padrao.finditer(linha):
                if _FICTICIO.search(linha):
                    continue
                achados.append({"regra": regra, "origem": origem, "linha": n, "valor": mascarar(m.group(0))})
    return achados


def _arquivos(raiz: Path) -> list[Path]:
    try:
        saida = subprocess.run(
            ["git", "ls-files", "--cached", "--others", "--exclude-standard"],
            cwd=raiz,
            capture_output=True,
            text=True,
            check=True,
        ).stdout.splitlines()
        return [raiz / p for p in saida]
    except (OSError, subprocess.CalledProcessError):
        return [p for p in raiz.rglob("*") if p.is_file()]


def varrer_arvore(raiz: Path) -> list[dict]:
    repo = Path(
        subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=raiz, capture_output=True, text=True).stdout.strip()
        or raiz
    )
    achados = []
    for arquivo in _arquivos(repo):
        if not arquivo.is_file() or arquivo.suffix.lower() in _BINARIO:
            continue
        rel = arquivo.relative_to(repo).as_posix()
        if raiz != repo and not arquivo.is_relative_to(raiz):
            continue
        if _IGNORAR.search(rel):
            continue
        try:
            texto = arquivo.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        achados += varrer_texto(texto, rel)
    return achados


def varrer_historico(raiz: Path) -> list[dict]:
    """Todas as linhas ADICIONADAS em qualquer commit de qualquer branch."""
    proc = subprocess.Popen(
        [
            "git",
            "log",
            "-p",
            "--all",
            "--no-color",
            "--format=commit %H",
            "--",
            ".",
            ":(exclude)graphify-out",
            ":(exclude)*.png",
            ":(exclude)*.xlsx",
            ":(exclude)*.onnx",
        ],
        cwd=raiz,
        stdout=subprocess.PIPE,
        text=True,
        errors="ignore",
    )
    achados, commit, arquivo = [], "", ""
    vistos = set()
    for linha in proc.stdout:
        if linha.startswith("commit "):
            commit = linha.split()[1][:10]
        elif linha.startswith("+++ b/"):
            arquivo = linha[6:].strip()
        elif linha.startswith("+") and not linha.startswith("+++") and not _IGNORAR.search(arquivo):
            for a in varrer_texto(linha[1:], f"{commit}:{arquivo}"):
                chave = (a["regra"], a["valor"])
                if chave not in vistos:
                    vistos.add(chave)
                    achados.append(a)
    proc.wait()
    return achados


def conferir_rls(pasta: Path) -> dict:
    sql = "\n".join(p.read_text().lower() for p in sorted(pasta.glob("*.sql")))
    tabelas = sorted(set(re.findall(r"create table (?:if not exists )?(?:public\.)?(\w+)", sql)))
    com_rls = set(re.findall(r"alter table (?:if exists )?(?:public\.)?(\w+)\s+enable row level security", sql))
    com_politica = set(re.findall(r"create policy [^;]*? on (?:public\.)?(\w+)", sql, flags=re.S))
    # "Negar tudo" também isola: RLS ligado + acesso revogado de anon/authenticated
    # (só o backend, com service_role, lê, e ele filtra por tenant_id).
    revogadas = set()
    for alvo in re.findall(r"revoke all on ([^;]*?) from[^;]*anon", sql, flags=re.S):
        revogadas |= set(re.findall(r"(?:public\.)?(\w+)", alvo))
    return {
        "tabelas": tabelas,
        "sem_rls": [t for t in tabelas if t not in com_rls],
        "sem_politica": [t for t in tabelas if t not in com_politica and t not in revogadas],
        "negar_tudo": sorted(t for t in tabelas if t in revogadas),
    }


_CHAMADA = re.compile(
    r"urlopen\(|urllib\.request\.Request\(|requests\.(get|post|put|delete)\(|httpx\.|self\.transporte\(|self\._get\("
)


def conferir_ssrf(pasta: Path) -> dict:
    """Heurística: chamada de rede numa ROTA, ou com URL montada a partir de
    corpo/entrada do usuário, é suspeita. As demais usam URL fixa ou da
    configuração do servidor (variável de ambiente)."""
    chamadas, suspeitos = [], []
    for arquivo in sorted(pasta.rglob("*.py")):
        for n, linha in enumerate(arquivo.read_text().splitlines(), 1):
            if _CHAMADA.search(linha):
                rel = arquivo.relative_to(pasta).as_posix()
                chamadas.append(f"{rel}:{n}")
                if rel.startswith("rotas/") or re.search(
                    r"\b(corpo|entrada|body)\.get\(|request\.(query_params|json)", linha
                ):
                    suspeitos.append(f"{rel}:{n}: {linha.strip()[:120]}")
    return {"chamadas": chamadas, "suspeitos": suspeitos}


if __name__ == "__main__":
    raiz = Path(__file__).resolve().parents[2]
    print(
        json.dumps({"arvore": varrer_arvore(raiz), "historico": varrer_historico(raiz)}, ensure_ascii=False, indent=2)
    )
