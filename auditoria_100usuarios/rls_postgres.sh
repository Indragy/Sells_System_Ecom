#!/usr/bin/env bash
# Postgres local temporário: cria os papéis do Supabase (anon, authenticated, service_role),
# aplica as migrations, grava dados de 2 empresas como service_role e tenta ler como anon e authenticated.
set -uo pipefail
RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
BIN="$(ls -d /usr/lib/postgresql/*/bin | sort -V | tail -1)"
DIR="$(mktemp -d)"; chown postgres "$DIR"
C=(runuser -u postgres --)
"${C[@]}" "$BIN/initdb" -D "$DIR/d" -U postgres -A trust >/dev/null
"${C[@]}" "$BIN/pg_ctl" -D "$DIR/d" -o "-k $DIR -p 54331 -c listen_addresses=''" -l "$DIR/log" start >/dev/null
trap '"${C[@]}" "$BIN/pg_ctl" -D "$DIR/d" stop -m fast >/dev/null; rm -rf "$DIR"' EXIT
P=(psql -h "$DIR" -p 54331 -U postgres -d postgres -v ON_ERROR_STOP=0 -qAt)
"${P[@]}" -c "create role anon nologin; create role authenticated nologin; create role service_role nologin bypassrls;
              grant usage on schema public to anon, authenticated, service_role;
              alter default privileges in schema public grant all on tables to anon, authenticated, service_role;"
for f in "$RAIZ"/supabase/migrations/*.sql; do "${P[@]}" -f "$f" >/dev/null 2>&1; done
"${P[@]}" -c "grant all on all tables in schema public to service_role;"
"${P[@]}" -c "set role service_role; insert into dados_empresa(tenant_id,chave,valor) values ('empresa-a','x','{\"s\":1}'),('empresa-b','x','{\"s\":2}');"
for papel in anon authenticated; do
  for t in pedidos_historico snapshots_importacao chat_logs decisoes_compra dados_empresa assinaturas; do
    saida=$("${P[@]}" -c "set role $papel; select count(*) from public.$t;" 2>&1 | tail -1)
    escrita=$("${P[@]}" -c "set role $papel; insert into public.dados_empresa(tenant_id,chave,valor) values ('x','y','{}');" 2>&1 | tail -1)
    echo "$papel $t leitura=[$saida]"
  done
  echo "$papel escrita em dados_empresa=[$escrita]"
done
echo "service_role lê: $("${P[@]}" -c "set role service_role; select count(*) from dados_empresa;")"
