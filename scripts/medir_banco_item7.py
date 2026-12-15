"""Item 7: antes/depois no banco, com pg_stat_statements e EXPLAIN.

Sobe um Postgres 16 temporário (com pg_stat_statements), aplica todas as
migrações, gera pedidos e decisões SINTÉTICOS e mede:

1. Consulta de período ("faturamento do mês passado")
   - antes: `buscar_historico_completo` = páginas de 1.000 linhas com
     `select *` de TODO o histórico da empresa, somadas em Python;
   - depois: uma chamada a `metricas_periodo`.
2. Fechamento de decisões
   - antes: 1 UPDATE por decisão;
   - depois: uma chamada a `fechar_decisoes_em_lote`.
3. Equivalência: `metricas_periodo` (SQL) == `consultar_periodo` (pandas)
   em 8 períodos, campo a campo.

Uso: python scripts/medir_banco_item7.py  (precisa de initdb/pg_ctl/psql).
Sem rede, sem chave, sem dado real.
"""

# Script de medição local: todo SQL aqui é montado só com constantes do próprio
# script (sem entrada externa), e as tabelas markdown são longas por natureza.
# ruff: noqa: S608, E501
from __future__ import annotations

import glob
import io
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "src"))

from historico import _normalizar_metricas_sql, consultar_periodo  # noqa: E402

PORTA = "54331"
LINHAS_POR_EMPRESA = 60_000
EMPRESAS_RUIDO = 9
DECISOES = 500
REFERENCIA = pd.Timestamp("2026-12-10")
PERIODOS = [
    "mes_anterior",
    "mes_atual",
    "semana_anterior",
    "trimestre_anterior",
    "trimestre_atual",
    "ultimos_7_dias",
    "ultimos_30_dias",
    "ultimos_90_dias",
]


def _bin() -> str:
    return sorted(glob.glob("/usr/lib/postgresql/*/bin"))[-1]


class Banco:
    def __init__(self):
        self.dir = tempfile.mkdtemp()
        self.como = ["runuser", "-u", "postgres", "--"] if os.geteuid() == 0 else []
        if self.como:
            shutil.chown(self.dir, "postgres")
        b = _bin()
        subprocess.run(
            [*self.como, f"{b}/initdb", "-D", f"{self.dir}/dados", "-U", "postgres", "-A", "trust"],
            check=True,
            capture_output=True,
        )
        opcoes = (
            f"-k {self.dir} -p {PORTA} -c listen_addresses='' "
            "-c shared_preload_libraries=pg_stat_statements -c pg_stat_statements.track=all"
        )
        subprocess.run(
            [
                *self.como,
                f"{b}/pg_ctl",
                "-D",
                f"{self.dir}/dados",
                "-o",
                opcoes,
                "-l",
                f"{self.dir}/log",
                "-w",
                "start",
            ],
            check=True,
            capture_output=True,
        )
        self.url = f"postgresql://postgres@/postgres?host={self.dir}&port={PORTA}"

    def sql(self, texto: str, *extra: str) -> str:
        r = subprocess.run(
            ["psql", self.url, "-X", "-q", "-At", "-v", "ON_ERROR_STOP=1", *extra],
            input=texto,
            capture_output=True,
            text=True,
        )
        if r.returncode:
            raise RuntimeError(r.stderr)
        return r.stdout

    def parar(self):
        subprocess.run(
            [*self.como, f"{_bin()}/pg_ctl", "-D", f"{self.dir}/dados", "stop", "-m", "fast"], capture_output=True
        )
        shutil.rmtree(self.dir, ignore_errors=True)


def preparar(db: Banco) -> None:
    db.sql("""
      create role anon; create role authenticated;
      create schema auth;
      create function auth.jwt() returns jsonb language sql stable as
        $$ select coalesce(nullif(current_setting('request.jwt.claims', true), ''), '{}')::jsonb $$;
      create function auth.uid() returns uuid language sql stable as
        $$ select nullif(auth.jwt() ->> 'sub', '')::uuid $$;
      create extension pg_stat_statements;
    """)
    for arq in sorted((RAIZ / "supabase" / "migrations").glob("*.sql")):
        db.sql("", "-f", str(arq))
    # Pedidos sintéticos: 10 empresas x 60 mil linhas, 400 dias até a referência.
    # Status, canal, categoria e custo variam (inclui nulos e custo parcial).
    empresas = ["bench"] + [f"ruido{i}" for i in range(EMPRESAS_RUIDO)]
    for e in empresas:
        db.sql(f"""
          insert into public.pedidos_historico (tenant_id, id_pedido, data_venda, canal, sku, categoria,
            quantidade, preco_unitario, status_normalizado, custo_total_estimado)
          select '{e}', 'P' || g, date '2026-12-10' - (g % 400),
                 case when g % 20 = 0 then null else (array['Shopee','Mercado Livre','Site','Amazon'])[1 + g % 4] end,
                 'SKU' || lpad((g % 1000)::text, 4, '0'),
                 case when g % 25 = 0 then null else 'Cat' || (g % 12) end,
                 1 + (g % 5), round((10 + (g % 97) * 1.37)::numeric, 2),
                 (array['entregue','entregue','entregue','em_transito','sem_status','cancelado','devolvido'])[1 + g % 7],
                 case when g % 3 = 0 then null else round(((1 + (g % 5)) * (4 + (g % 97) * 0.61))::numeric, 2) end
            from generate_series(1, {LINHAS_POR_EMPRESA}) g;
        """)
    db.sql(f"""
      insert into public.decisoes_compra (tenant_id, analise_id, sku, decisao, criado_em)
      select case when g % 2 = 0 then 'bench' else 'ruido0' end, 'a1', 'SKU' || g, 'aceitou', now() - interval '20 days'
        from generate_series(1, {DECISOES * 2}) g;
      vacuum analyze;
    """)


def historico_como_pandas(db: Banco) -> pd.DataFrame:
    csv = db.sql(
        "copy (select data_venda, sku, canal, categoria, quantidade, preco_unitario, status_normalizado,"
        " custo_total_estimado from public.pedidos_historico where tenant_id = 'bench') to stdout with csv header"
    )
    df = pd.read_csv(io.StringIO(csv))
    df["data"] = pd.to_datetime(df["data_venda"])
    df["sku"] = df["sku"].astype(str)
    return df


def _igual(a, b) -> bool:
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_igual(a[k], b[k]) for k in a)
    if isinstance(a, float) or isinstance(b, float):
        if a is None or b is None:
            return a is None and b is None
        return math.isclose(float(a), float(b), rel_tol=1e-9, abs_tol=1e-6)
    return a == b


def equivalencia(db: Banco) -> list[str]:
    from historico import PERIODOS_NOMEADOS

    df = historico_como_pandas(db)
    linhas = []
    falhas = 0
    for nome in PERIODOS:
        esperado = consultar_periodo(df, nome, REFERENCIA)
        inicio, fim = PERIODOS_NOMEADOS[nome](REFERENCIA)
        bruto = db.sql(f"select public.metricas_periodo('bench', '{inicio.date()}', '{fim.date()}')")
        obtido = _normalizar_metricas_sql(json.loads(bruto))
        for k in ("periodo", "inicio", "fim"):
            esperado.pop(k, None)
        ok = _igual(esperado, obtido)
        falhas += not ok
        linhas.append(
            f"| {nome} | {esperado['n_pedidos_total']} | {esperado['faturamento_total']:.2f} | "
            f"{obtido['faturamento_total']:.2f} | {'igual' if ok else 'DIFERENTE'} |"
        )
        if not ok:
            for k in esperado:
                if not _igual(esperado[k], obtido.get(k)):
                    linhas.append(f"|  campo {k} | | {str(esperado[k])[:60]} | {str(obtido.get(k))[:60]} | |")
    linhas.append(f"\nPeríodos diferentes: {falhas}")
    if falhas:
        raise SystemExit("\n".join(linhas))
    return linhas


def _stats(db: Banco, filtro: str) -> tuple[int, float, int, int]:
    out = db.sql(
        "select coalesce(sum(calls),0), coalesce(sum(total_exec_time),0), coalesce(sum(rows),0),"
        " coalesce(sum(shared_blks_hit + shared_blks_read),0)"
        f" from pg_stat_statements where toplevel and query ilike '{filtro}'"
    )
    c, t, r, b = out.strip().split("|")
    return int(c), float(t), int(r), int(b)


def medir(db: Banco) -> list[str]:
    linhas = []
    # --- 1. período: antes (páginas de 1.000 com select *) x depois (rpc) ---
    db.sql("select pg_stat_statements_reset()")
    t0 = time.perf_counter()
    paginas = []
    for i in range(0, LINHAS_POR_EMPRESA + 1000, 1000):
        paginas.append(f"select * from public.pedidos_historico where tenant_id = 'bench' limit 1000 offset {i};")
    saida_antes = db.sql("\n".join(paginas))
    t_antes = time.perf_counter() - t0
    antes = _stats(db, "select * from public.pedidos_historico%")
    db.sql("select pg_stat_statements_reset()")
    t0 = time.perf_counter()
    saida_depois = db.sql("select public.metricas_periodo('bench', '2026-11-01', '2026-12-01');")
    t_depois = time.perf_counter() - t0
    depois = _stats(db, "select public.metricas_periodo%")
    linhas += [
        "### Consulta de período (empresa com 60.000 linhas; mês anterior)",
        "",
        "| | chamadas ao banco | tempo de execução no banco (ms) | linhas devolvidas | blocos lidos | bytes devolvidos ao app | tempo total no psql (s) |",
        "|---|---|---|---|---|---|---|",
        f"| antes (`select *` paginado) | {antes[0]} | {antes[1]:.1f} | {antes[2]} | {antes[3]} | {len(saida_antes.encode())} | {t_antes:.2f} |",
        f"| depois (`metricas_periodo`) | {depois[0]} | {depois[1]:.1f} | {depois[2]} | {depois[3]} | {len(saida_depois.encode())} | {t_depois:.2f} |",
        "",
    ]
    # --- 2. fechamento: antes (1 UPDATE por decisão) x depois (lote) ---
    ids = [
        int(x) for x in db.sql("select id from public.decisoes_compra where tenant_id = 'bench' order by id").split()
    ]
    db.sql("select pg_stat_statements_reset()")
    updates = "\n".join(
        f"update public.decisoes_compra set resultado_calculado_em = now(), resultado_vendeu_qtd = 3,"
        f" resultado_rompeu = false, resultado_sobrou_qtd = 1 where id = {i} and tenant_id = 'bench';"
        for i in ids
    )
    t0 = time.perf_counter()
    db.sql(updates)
    t_antes = time.perf_counter() - t0
    antes = _stats(db, "update public.decisoes_compra%")
    db.sql("update public.decisoes_compra set resultado_calculado_em = null")
    resultados = json.dumps(
        [
            {
                "id": i,
                "resultado_calculado_em": "2026-12-10T00:00:00+00:00",
                "resultado_vendeu_qtd": 3,
                "resultado_rompeu": False,
                "resultado_sobrou_qtd": 1,
            }
            for i in ids
        ]
    )
    db.sql("select pg_stat_statements_reset()")
    t0 = time.perf_counter()
    n = db.sql(f"select public.fechar_decisoes_em_lote('bench', '{resultados}'::jsonb);").strip()
    t_depois = time.perf_counter() - t0
    depois = _stats(db, "select public.fechar_decisoes_em_lote%")
    outra = db.sql(
        "select count(*) from public.decisoes_compra where tenant_id = 'ruido0' and resultado_calculado_em is not null"
    )
    linhas += [
        f"### Fechamento de {len(ids)} decisões",
        "",
        "| | chamadas ao banco (= idas HTTP pelo PostgREST) | tempo de execução no banco (ms) | tempo total no psql (s) |",
        "|---|---|---|---|",
        f"| antes (1 UPDATE por decisão) | {antes[0]} | {antes[1]:.1f} | {t_antes:.2f} |",
        f"| depois (`fechar_decisoes_em_lote`) | {depois[0]} | {depois[1]:.1f} | {t_depois:.2f} |",
        "",
        f"Linhas atualizadas pelo lote: {n}. Decisões de outra empresa tocadas: {outra.strip()} (esperado 0).",
        "",
    ]
    # --- 3. EXPLAIN ---
    linhas += ["### EXPLAIN (ANALYZE, BUFFERS)", "", "Antes, última página do `select *` paginado:", "```"]
    linhas.append(
        db.sql(
            "explain (analyze, buffers, costs off, timing off) select * from public.pedidos_historico"
            f" where tenant_id = 'bench' limit 1000 offset {LINHAS_POR_EMPRESA - 1000}"
        ).strip()
    )
    linhas += ["```", "", "Depois, o filtro que `metricas_periodo` usa (mês anterior):", "```"]
    linhas.append(
        db.sql(
            "explain (analyze, buffers, costs off, timing off) select count(*), sum(quantidade * preco_unitario)"
            " from public.pedidos_historico where tenant_id = 'bench'"
            " and data_venda >= '2026-11-01' and data_venda < '2026-12-01'"
        ).strip()
    )
    linhas += ["```", "", "Decisões abertas (índice parcial novo):", "```"]
    db.sql("update public.decisoes_compra set resultado_calculado_em = null; analyze public.decisoes_compra;")
    linhas.append(
        db.sql(
            "explain (analyze, buffers, costs off, timing off) select id, sku, criado_em from public.decisoes_compra"
            " where tenant_id = 'bench' and resultado_calculado_em is null and criado_em <= now()"
        ).strip()
    )
    linhas.append("```")
    return linhas


def main() -> None:
    db = Banco()
    try:
        preparar(db)
        print("## Equivalência SQL x pandas (empresa 'bench', referência 2026-12-10)\n")
        print("| período | pedidos | faturamento pandas | faturamento SQL | resultado |\n|---|---|---|---|---|")
        print("\n".join(equivalencia(db)))
        print("\n## Antes / depois\n")
        print("\n".join(medir(db)))
    finally:
        db.parar()


if __name__ == "__main__":
    main()
