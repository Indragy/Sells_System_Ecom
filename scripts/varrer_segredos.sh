#!/usr/bin/env bash
# Varredura de segredos no repositório (arquivos versionados e histórico).
# Imprime SÓ o caminho (e o commit, no histórico), nunca o valor.
set -euo pipefail
cd "$(dirname "$0")/.."
PADRAO='sk_live_[0-9A-Za-z]{10,}|rk_live_[0-9A-Za-z]{10,}|sk-ant-[A-Za-z0-9_-]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY|xox[bpas]-[0-9A-Za-z-]{10,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AIza[0-9A-Za-z_-]{35}|eyJhbGciOi[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{20,}|whsec_[A-Za-z0-9]{24,}|https://[0-9a-f]{32}@[a-z0-9.]*sentry\.io'
echo "== arquivos de ambiente versionados (só .example é aceito)"
git ls-files | grep -iE '(^|/)\.env($|\.)|credentials|\.pem$|\.key$|id_rsa' || true
echo "== arquivos atuais com padrão de segredo"
git grep -lIE "$PADRAO" || true
echo "== histórico (commit e arquivo)"
git log --all -G "$PADRAO" --format='COMMIT %h' --name-only | grep -v '^$' || true
