"""Roda o Alfred nas planilhas SIMULADAS e compara com o gabarito e com uma média móvel simples.

Uso:  python simulacao/gerar_loja.py && python simulacao/comparar.py [--pior-prazo]
Saída: simulacao/dados/resultado.json + tabelas no terminal (usadas no RESULTADO.md).

Regras do teste (iguais para as duas políticas):
- Decisão única em 01/12/2026; horizonte de 60 dias de demanda REAL (do gabarito).
- Mesmo estoque inicial; o "em trânsito" chega no dia 5 (premissa).
- Mesmo fornecedor (o recomendado pelo Alfred); o pedido chega no prazo REAL sorteado
  no gabarito, não no prazo declarado.
- Média móvel (MM28): d = média das vendas válidas dos últimos 28 dias (com zeros;
  SKU novo: desde a 1ª venda). PP = d × prazo declarado, sem estoque de segurança.
  Q = d × max(30, prazo) − posição, só se posição <= PP; sobe para MOQ e caixa.
- Alfred: quantidade_sugerida exatamente como ele devolve.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
sys.path.insert(0, str(RAIZ / "src"))

from analysis import analisar_skus  # noqa: E402
from fontes import FontePlanilhas  # noqa: E402
from forecast import carregar_calendario_comercial  # noqa: E402

HOJE = pd.Timestamp("2026-12-01")
HORIZ_PREV = 30
HORIZ_SIM = 60
DIA_TRANSITO = 5
ENT = AQUI / "dados" / "entrada"
GAB = AQUI / "dados" / "gabarito"


def grupos(s: pd.Series, forn_var: set) -> list[str]:
    g = []
    if s.tipo == "intermitente":
        g.append("intermitente")
    if s.tipo == "novo":
        g.append("novo (<30 dias)")
    if s.ruptura_hist:
        g.append("ruptura no histórico")
    if s.ruptura_atual:
        g.append("ruptura hoje (estoque 0)")
    if s.promocao:
        g.append("promoção pico+queda")
    if s.devolucao >= 0.10:
        g.append("devolução alta")
    if s.fornecedor_rec in forn_var:
        g.append("fornecedor prazo variável")
    if not g or g == ["fornecedor prazo variável"]:
        g.insert(0, "regular")
    return g


def simular(estoque: int, transito: int, q: int, chegada: int, demanda: np.ndarray) -> tuple[int, int, int]:
    """Devolve (unidades perdidas, dias com ruptura, estoque final)."""
    est, perdida, dias_rup = estoque, 0, 0
    for t, dem in enumerate(demanda):
        if t == DIA_TRANSITO:
            est += transito
        if t == chegada:
            est += q
        servido = min(est, dem)
        est -= servido
        if dem > servido:
            perdida += dem - servido
            dias_rup += 1
    return perdida, dias_rup, est


def main() -> None:
    dados = FontePlanilhas(ENT / "vendas.csv", ENT / "estoque.csv", ENT / "fornecedores.csv").carregar()
    eventos = carregar_calendario_comercial(RAIZ / "data" / "calendario_comercial.json")  # igual à API
    res = analisar_skus(dados.vendas, dados.estoque, dados.fornecedores, hoje=HOJE, eventos_comerciais=eventos)
    res = res.resumo.set_index("sku")

    skus = pd.read_csv(GAB / "skus.csv").set_index("sku")
    real = pd.read_csv(GAB / "demanda_real.csv", parse_dates=["data"])
    lt_real = pd.read_csv(GAB / "lead_time_real.csv").set_index("fornecedor")["lead_time_real_proximo_pedido"]
    if "--pior-prazo" in sys.argv:  # estresse: fornecedores variáveis entregam no prazo máximo declarado
        lt_real = lt_real.copy()
        lt_real[["Beta Importados", "Delta Trading"]] = [45, 50]
    futuro = real[real.data >= HOJE].pivot(index="data", columns="sku", values="demanda_real").fillna(0).astype(int)
    assert len(futuro) == HORIZ_SIM

    v = dados.vendas
    v = v[(v.data >= HOJE - pd.Timedelta(days=28)) & (v.data < HOJE)]
    soma28 = v.groupby("sku").quantidade.sum()
    primeira = dados.vendas.groupby("sku").data.min()

    linhas = []
    for sku, s in skus.iterrows():
        r = res.loc[sku]
        forn = r.fornecedor_recomendado
        lt_decl = int(r.lead_time_dias)
        dem = futuro[sku].to_numpy()
        real30 = int(dem[:HORIZ_PREV].sum())

        dias_mm = min(28, max(1, (HOJE - primeira.get(sku, HOJE - pd.Timedelta(days=28))).days))
        mm = float(soma28.get(sku, 0)) / dias_mm
        posicao = int(s.estoque) + int(s.transito)
        pp_mm = mm * lt_decl
        q_mm = 0
        if posicao <= pp_mm and mm > 0:
            nec = mm * max(30, lt_decl) - posicao
            if nec > 0:
                q_mm = math.ceil(max(nec, s.moq) / s.caixa) * s.caixa
        q_alf = int(r.quantidade_sugerida)
        chegada = int(lt_real[forn])
        custo = float(r.custo_unitario)
        margem = float(s.preco) - float(s.custo)

        linha = {"sku": sku, "fornecedor_rec": forn, "metodo": r.metodo_previsao, "real30": real30,
                 "prev_alfred30": float(r.velocidade_referencia) * HORIZ_PREV,  # taxa usada na compra (com piso e teto)
                 "prev_alfred_cru30": float(r.previsao_demanda_diaria) * HORIZ_PREV, "prev_mm30": mm * HORIZ_PREV,
                 "q_alfred": q_alf, "q_mm": q_mm, "custo": custo, "margem": margem}
        for nome, q in (("alfred", q_alf), ("mm", q_mm)):
            perdida, dias_rup, final = simular(int(s.estoque), int(s.transito), q, chegada, dem)
            linha |= {f"perdida_{nome}": perdida, f"dias_rup_{nome}": dias_rup, f"final_{nome}": final,
                      f"compra_rs_{nome}": q * custo, f"parado_rs_{nome}": final * custo,
                      f"margem_perdida_{nome}": perdida * margem}
        linhas.append(linha)
    df = pd.DataFrame(linhas).set_index("sku")
    df = df.join(skus[["tipo", "ruptura_hist", "ruptura_atual", "promocao", "devolucao"]])
    forn_var = {"Beta Importados", "Delta Trading"}
    df["grupos"] = [grupos(df.loc[k], forn_var) for k in df.index]

    def metricas(d: pd.DataFrame) -> dict:
        a = d.real30.sum()
        out = {"skus": len(d), "demanda_real_30d": int(a)}
        for nome, col in (("alfred", "prev_alfred30"), ("mm", "prev_mm30")):
            out[f"wape_{nome}"] = round(100 * (d[col] - d.real30).abs().sum() / a, 1) if a else None
            out[f"vies_{nome}"] = round(100 * (d[col] - d.real30).sum() / a, 1) if a else None
            out[f"perdida_un_{nome}"] = int(d[f"perdida_{nome}"].sum())
            out[f"margem_perdida_rs_{nome}"] = round(float(d[f"margem_perdida_{nome}"].sum()))
            out[f"skus_com_ruptura_{nome}"] = int((d[f"perdida_{nome}"] > 0).sum())
            out[f"compra_rs_{nome}"] = round(float(d[f"compra_rs_{nome}"].sum()))
            out[f"parado_rs_{nome}"] = round(float(d[f"parado_rs_{nome}"].sum()))
        return out

    todos = sorted({g for gs in df.grupos for g in gs}, key=lambda x: (x != "regular", x))
    tabela = {"TOTAL": metricas(df)} | {g: metricas(df[df.grupos.apply(lambda gs, g=g: g in gs)]) for g in todos}

    # Devolução: o gabarito conta a demanda BRUTA (inclui o que volta). Mostra também a líquida.
    dv = df[df.devolucao >= 0.10]
    liq = (dv.real30 * (1 - dv.devolucao)).sum()
    tabela["devolução alta"]["vies_alfred_vs_liquida"] = round(100 * (dv.prev_alfred30.sum() - liq) / liq, 1)
    tabela["devolução alta"]["vies_mm_vs_liquida"] = round(100 * (dv.prev_mm30.sum() - liq) / liq, 1)

    saida = {"aviso": "DADOS SIMULADOS (semente fixa) - não são dados de loja real",
             "hoje": str(HOJE.date()), "lead_time_real": lt_real.to_dict(),
             "metodos_alfred": df.metodo.value_counts().to_dict(), "avisos_ingestao": len(dados.avisos),
             "linhas_rejeitadas": len(dados.linhas_rejeitadas), "tabela": tabela}
    sufixo = "_pior_prazo" if "--pior-prazo" in sys.argv else ""
    (AQUI / "dados" / f"resultado{sufixo}.json").write_text(json.dumps(saida, ensure_ascii=False, indent=2), encoding="utf-8")
    df.drop(columns="grupos").to_csv(AQUI / "dados" / f"resultado_por_sku{sufixo}.csv")

    cols = ["skus", "wape_alfred", "wape_mm", "vies_alfred", "vies_mm", "perdida_un_alfred", "perdida_un_mm",
            "margem_perdida_rs_alfred", "margem_perdida_rs_mm", "compra_rs_alfred", "compra_rs_mm",
            "parado_rs_alfred", "parado_rs_mm"]
    print(pd.DataFrame(tabela).T[cols].to_string())
    print("vies vs demanda líquida (devolução):", tabela["devolução alta"]["vies_alfred_vs_liquida"],
          tabela["devolução alta"]["vies_mm_vs_liquida"])
    print("métodos:", saida["metodos_alfred"], "| LT real:", saida["lead_time_real"])


if __name__ == "__main__":
    main()
