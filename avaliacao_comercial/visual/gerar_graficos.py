"""Gera os 12 gráficos (SVG) e o dashboard.html a partir de visual/dados/*.csv.

Nenhum valor é digitado aqui: tudo sai dos CSVs (ver gerar_dados.py). Regra
visual de veracidade: MEDIDO/LIDO = marca sólida; HIPOTESE/SIMULADO =
hachura ou linha tracejada; NAO_VERIFICADO = espaço vazio com o rótulo
"não verificado". Paleta validada para daltonismo (skill dataviz:
scripts/validate_palette.js, 3 slots, modo claro).

Uso: python avaliacao_comercial/visual/gerar_graficos.py
Depois: node avaliacao_comercial/visual/exportar_png.js (PNG a partir dos SVG)
"""

from __future__ import annotations

import csv
import html
import math
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

AQUI = Path(__file__).resolve().parent
DADOS = AQUI / "dados"
SAIDA = AQUI / "graficos"
GERADO_EM = "09/12/2026"
FONTE_AVALIACAO = "Avaliação comercial de 07/12/2026 (commit 68f317d); mudanças de 09/12 não reavaliadas"

W, H = 960, 560
FONTE = "system-ui, -apple-system, 'Segoe UI', 'DejaVu Sans', sans-serif"
TINTA, TINTA2, GRADE, EIXO, FUNDO = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#ffffff"
S1, S2, S3, S4 = "#257de0", "#f47230", "#00b894", "#6a4ce2"  # slots 1, 2, 3 e violeta (só como neutro de apoio)
BOM, ATENCAO, SERIO, CRITICO = "#0aac23", "#fbb315", "#f18a59", "#dc3c3d"
NEUTRO = "#9c9c9c"
SOLIDAS = {"MEDIDO", "LIDO"}


# ------------------------------------------------------------------ utilidades
def ler(nome: str) -> list[dict]:
    with (DADOS / nome).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def num(v: float, casas: int = 1) -> str:
    """Número em pt-BR: milhar com ponto, decimal com vírgula."""
    texto = f"{v:,.{casas}f}"
    return texto.replace(",", "§").replace(".", ",").replace("§", ".")


def brl(v: float, casas: int = 0) -> str:
    sinal = "−" if v < 0 else ""
    return f"{sinal}R$ {num(abs(v), casas)}"


def esc(t) -> str:
    return html.escape(str(t), quote=True)


def solido(origem: str) -> bool:
    return origem.upper() in SOLIDAS


def hachura_id(cor: str) -> str:
    return "h" + cor.lstrip("#")


def preenchimento(cor: str, origem: str) -> str:
    return cor if solido(origem) else f"url(#{hachura_id(cor)})"


class Svg:
    def __init__(self, titulo: str, subtitulo: str, rodape: str, largura: int = W, altura: int = H):
        self.w, self.h = largura, altura
        self.titulo, self.subtitulo, self.rodape = titulo, subtitulo, rodape
        self.partes: list[str] = []
        self.cores_hachura: set[str] = set()

    def add(self, s: str) -> None:
        self.partes.append(s)

    def texto(self, x, y, t, tam=12, cor=TINTA2, ancora="start", peso="normal", extra="") -> None:
        self.add(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tam}" fill="{cor}" text-anchor="{ancora}" '
            f'font-weight="{peso}" {extra}>{esc(t)}</text>'
        )

    def ret(self, x, y, w, h, cor, origem="MEDIDO", dica="", raio=0, borda="") -> None:
        if not solido(origem):
            self.cores_hachura.add(cor)
        contorno = f'stroke="{borda}" stroke-width="1.5"' if borda else ""
        if not solido(origem) and not borda:
            contorno = f'stroke="{cor}" stroke-width="1.5"'
        self.add(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{max(w, 0):.1f}" height="{max(h, 0):.1f}" rx="{raio}" '
            f'fill="{preenchimento(cor, origem)}" {contorno}><title>{esc(dica)}</title></rect>'
        )

    def linha(self, x1, y1, x2, y2, cor=EIXO, larg=1, tracejado=False) -> None:
        dash = 'stroke-dasharray="6 4"' if tracejado else ""
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{cor}" stroke-width="{larg}" {dash}/>')

    def caminho(self, pontos, cor, larg=2, tracejado=False, fechado=False, fill="none", opac=1.0, dica="") -> None:
        d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pontos) + (" Z" if fechado else "")
        dash = 'stroke-dasharray="7 5"' if tracejado else ""
        self.add(
            f'<path d="{d}" fill="{fill}" fill-opacity="{opac}" stroke="{cor}" stroke-width="{larg}" {dash} '
            f'stroke-linejoin="round"><title>{esc(dica)}</title></path>'
        )

    def ponto(self, x, y, cor, dica="", r=5, vazio=False) -> None:
        fill = FUNDO if vazio else cor
        self.add(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{fill}" stroke="{cor}" stroke-width="2">'
            f"<title>{esc(dica)}</title></circle>"
        )

    def legenda(self, itens, x=40, y=88) -> None:
        """itens: (rótulo, cor, origem|'linha'|'linha_tracejada')."""
        cx = x
        for rotulo, cor, tipo in itens:
            if tipo == "linha":
                self.linha(cx, y - 4, cx + 22, y - 4, cor, 2.5)
                cx += 28
            elif tipo == "linha_tracejada":
                self.linha(cx, y - 4, cx + 22, y - 4, cor, 2.5, tracejado=True)
                cx += 28
            else:
                self.ret(cx, y - 12, 14, 14, cor, tipo, rotulo, raio=2)
                cx += 20
            self.texto(cx, y, rotulo, 12.5, TINTA)
            cx += 9 * len(rotulo) * 0.78 + 26

    def render(self) -> str:
        defs = "".join(
            f'<pattern id="{hachura_id(c)}" patternUnits="userSpaceOnUse" width="7" height="7" '
            f'patternTransform="rotate(45)"><rect width="7" height="7" fill="{c}" fill-opacity="0.18"/>'
            f'<line x1="0" y1="0" x2="0" y2="7" stroke="{c}" stroke-width="3"/></pattern>'
            for c in sorted(self.cores_hachura)
        )
        cab = (
            f'<text x="40" y="38" font-size="21" font-weight="700" fill="{TINTA}">{esc(self.titulo)}</text>'
            f'<text x="40" y="62" font-size="13.5" fill="{TINTA2}">{esc(self.subtitulo)}</text>'
        )
        linhas = self.rodape.split("\n") + [NOTA_ORIGEM]
        rodape = "".join(
            f'<text x="40" y="{self.h - 12 - 15 * (len(linhas) - 1 - i):.0f}" font-size="11" fill="{TINTA2}">{esc(l)}</text>'
            for i, l in enumerate(linhas)
        )
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" width="{self.w}" '
            f'height="{self.h}" font-family="{FONTE}" role="img" aria-label="{esc(self.titulo)}">'
            f'<defs>{defs}</defs><rect width="100%" height="100%" fill="{FUNDO}"/>'
            f"{cab}{''.join(self.partes)}{rodape}</svg>"
        )


def eixo_y(svg: Svg, x0, x1, y0, y1, vmax, passos, fmt, titulo="", vmin=0.0) -> callable:
    """Grade horizontal e rótulos; devolve a função valor->y."""

    def y(v):
        return y1 - (v - vmin) / (vmax - vmin) * (y1 - y0)

    for i in range(passos + 1):
        v = vmin + (vmax - vmin) * i / passos
        svg.linha(x0, y(v), x1, y(v), GRADE if v != 0 else EIXO, 1)
        svg.texto(x0 - 8, y(v) + 4, fmt(v), 11.5, TINTA2, "end")
    if titulo:
        svg.texto(x0, y0 - 12, titulo, 11.5, TINTA2)
    return y


GRAFICOS: list[dict] = []


def registrar(arquivo: str, svg: Svg, legenda: str, tabela: list[dict]) -> None:
    SAIDA.mkdir(exist_ok=True)
    conteudo = svg.render()
    (SAIDA / f"{arquivo}.svg").write_text(conteudo, encoding="utf-8")
    GRAFICOS.append({"arquivo": arquivo, "svg": conteudo, "legenda": legenda, "titulo": svg.titulo, "tabela": tabela})


NOTA_ORIGEM = "Sólido = MEDIDO/LIDO · hachurado ou tracejado = HIPÓTESE/SIMULADO"


# ------------------------------------------------------------------ 1. radar
def g01_radar() -> None:
    dados = ler("pilares.csv")
    pilares = [d for d in dados if not d["subcriterio"]]
    meta = float(pilares[0]["meta_venda"])
    media = sum(float(p["nota"]) for p in pilares) / len(pilares)
    abaixo = sum(1 for p in pilares if float(p["nota"]) < meta)
    svg = Svg(
        f"Nenhum dos 4 pilares chega à meta para vender ({abaixo} de {len(pilares)} abaixo de {num(meta, 0)})",
        f"Nota de 0 a 10 por pilar (média {num(media, 2)}); a linha tracejada é a meta mínima para vender",
        f"Fonte: 01_analise_4_pilares.md — {FONTE_AVALIACAO}.\n"
        "Notas dos pilares: LIDAS do relatório. Meta 7: HIPÓTESE (não definida nos relatórios). Gerado em " + GERADO_EM,
    )
    cx, cy, r = 290, 305, 150
    n = len(pilares)

    def pt(i, v):
        ang = -math.pi / 2 + 2 * math.pi * i / n
        return cx + r * v / 10 * math.cos(ang), cy + r * v / 10 * math.sin(ang)

    for nivel in (2, 4, 6, 8, 10):
        svg.caminho([pt(i, nivel) for i in range(n)], GRADE, 1, fechado=True)
        svg.texto(cx - 6, pt(0, nivel)[1] + 4, num(nivel, 0), 10.5, TINTA2, "end")
    for i, p in enumerate(pilares):
        x, y = pt(i, 10)
        svg.linha(cx, cy, x, y, GRADE)
        ax, ay = pt(i, 11.6)
        anc = "middle" if abs(ax - cx) < 5 else ("start" if ax > cx else "end")
        svg.texto(ax, ay + 5, p["pilar"], 14, TINTA, anc, "600")
    svg.caminho([pt(i, meta) for i in range(n)], CRITICO, 2, tracejado=True, fechado=True, dica=f"Meta {meta}")
    svg.caminho(
        [pt(i, float(p["nota"])) for i, p in enumerate(pilares)], S1, 2.5, fechado=True, fill=S1, opac=0.15,
        dica="Notas dos pilares",
    )
    for i, p in enumerate(pilares):
        x, y = pt(i, float(p["nota"]))
        svg.ponto(x, y, S1, f"{p['pilar']}: {p['nota']}/10 ({p['origem']})")
        svg.texto(x + 10, y - 8, f"{p['nota']}/10", 13, TINTA, peso="700")
    svg.legenda([("Nota do pilar (LIDO)", S1, "linha"), (f"Meta para vender: {num(meta, 0)} (HIPÓTESE)", CRITICO, "linha_tracejada")])
    # quadro dos subcritérios mais fracos
    fracos = [d for d in dados if d["subcriterio"] and float(d["nota"]) == 0]
    svg.texto(610, 130, "Subcritérios que falharam ou não existem", 13, TINTA, peso="700")
    for i, d in enumerate(fracos[:11]):
        svg.texto(610, 154 + i * 22, f"✕ {d['pilar']}: {d['subcriterio']}", 11.5, TINTA)
    svg.texto(610, 154 + 11 * 22 + 6, "Nota do subcritério: FUNCIONA=10, PARCIAL=5, falha=0 (HIPÓTESE)", 10.5, TINTA2)
    registrar(
        "01_radar_pilares",
        svg,
        f"Mostra a nota de cada pilar contra a meta 7. Conclusão: nenhum pilar atinge a meta; aprendizado (3) é o pior. "
        "Limitação: a meta e as notas dos subcritérios são regra minha (HIPÓTESE); notas de 07/12, antes das mudanças de 09/12.",
        dados,
    )


# ------------------------------------------------------------------ 2. portões
def g02_portoes() -> None:
    dados = ler("portoes.csv")
    passou = sum(1 for d in dados if d["status"] == "PASSOU")
    bloq_abertos = sum(1 for d in dados if d["bloqueante"] == "sim" and d["status"] != "PASSOU")
    bloq_total = sum(1 for d in dados if d["bloqueante"] == "sim")
    svg = Svg(
        f"{passou} de {len(dados)} portões passaram; {bloq_abertos} de {bloq_total} bloqueantes seguem abertos",
        "Status de cada portão de aptidão (G1 a G15); bloqueantes com contorno grosso e marcados [B]",
        f"Fonte: 02_portoes_aptidao.md — {FONTE_AVALIACAO}. Origem: LIDO.\n"
        "Qualquer bloqueante em FALHOU ou NÃO VERIFICADO torna o produto INAPTO. Gerado em " + GERADO_EM,
        altura=620,
    )
    cores = {"PASSOU": (BOM, "✓", "#ffffff"), "FALHOU": (CRITICO, "✕", "#ffffff"), "NAO_VERIFICADO": (ATENCAO, "?", "#0b0b0b")}
    rotulo = {"PASSOU": "PASSOU", "FALHOU": "FALHOU", "NAO_VERIFICADO": "NÃO VERIFICADO"}
    cols, larg, alt = 5, 172, 132
    x0, y0 = 40, 110
    for i, d in enumerate(dados):
        c, l = i % cols, i // cols
        x, y = x0 + c * (larg + 10), y0 + l * (alt + 12)
        cor, icone, tinta = cores[d["status"]]
        bloq = d["bloqueante"] == "sim"
        svg.ret(x, y, larg, alt, cor, "LIDO", f"{d['portao']} {d['nome']}: {rotulo[d['status']]} — {d['evidencia']}",
                raio=6, borda=TINTA if bloq else "")
        if bloq:
            svg.add(f'<rect x="{x + 2}" y="{y + 2}" width="{larg - 4}" height="{alt - 4}" rx="5" fill="none" '
                    f'stroke="{TINTA}" stroke-width="3"/>')
        svg.texto(x + 12, y + 26, f"{d['portao']}{' [B]' if bloq else ''}", 16, tinta, peso="700")
        svg.texto(x + larg - 12, y + 27, icone, 20, tinta, "end", "700")
        palavras, linha_atual, linhas = d["nome"].split(), "", []
        for p in palavras:
            if len(linha_atual + " " + p) > 18:
                linhas.append(linha_atual)
                linha_atual = p
            else:
                linha_atual = (linha_atual + " " + p).strip()
        linhas.append(linha_atual)
        for k, t in enumerate(linhas[:2]):
            svg.texto(x + 12, y + 52 + k * 17, t, 13, tinta, peso="600")
        svg.texto(x + 12, y + alt - 30, rotulo[d["status"]], 12, tinta, peso="700")
        svg.texto(x + 12, y + alt - 12, f"gravidade: {d['gravidade'].lower()}", 11, tinta)
    svg.legenda([("Falhou", CRITICO, "LIDO"), ("Não verificado", ATENCAO, "LIDO"), ("Passou", BOM, "LIDO"),
                 ("Contorno grosso = bloqueante", "#ffffff", "LIDO")], y=94)
    registrar(
        "02_portoes",
        svg,
        f"Mostra os 15 portões com status e se bloqueiam a venda. Conclusão: nenhum passou; {bloq_abertos} bloqueantes "
        "abertos impedem até o piloto. Limitação: status de 07/12; G4 e G5 tiveram correções em 09/12 sem nova avaliação.",
        dados,
    )


# ------------------------------------------------------------------ 3. backtest
def g03_backtest() -> None:
    dados = ler("backtest.csv")
    conjuntos = ["estavel", "sazonal", "intermitente"]
    nomes_conj = {"estavel": "Venda estável", "sazonal": "Venda sazonal", "intermitente": "Venda intermitente"}
    recortes = ["todos", "A", "B", "C"]
    metodos = [("Alfred", S1), ("Média móvel 28 d", S2), ("Mesmo período ano anterior", S3)]
    idx = {(d["conjunto"], d["recorte"], d["metodo"]): d for d in dados}
    perdeu = [c for c in conjuntos if float(idx[(c, "todos", "Alfred")]["wape_pct"])
              > min(float(idx[(c, "todos", m)]["wape_pct"]) for m, _ in metodos[1:] if (c, "todos", m) in idx)]
    vmax = max(float(d["wape_pct"]) for d in dados if d["recorte"] in recortes)
    vmax = math.ceil(vmax / 20) * 20
    svg = Svg(
        f"O Alfred erra mais que um baseline simples em {len(perdeu)} de {len(conjuntos)} tipos de venda",
        "WAPE (erro absoluto ÷ demanda real; menor é melhor) por classe ABC, Alfred contra dois baselines",
        "Fonte: logs/backtest_previsao.json — previsão a cada 14 dias, jul–dez/2026, horizonte de 30 dias. "
        "Resultado MEDIDO sobre dados de entrada SIMULADOS (fictícios).\n"
        "O 'ano anterior' é favorecido: os dois anos sintéticos têm o mesmo padrão. Gerado em " + GERADO_EM,
    )
    svg.legenda([(m, c, "MEDIDO") for m, c in metodos])
    larg_painel, x_ini, y0, y1 = 290, 70, 130, 470
    for k, conj in enumerate(conjuntos):
        px = x_ini + k * (larg_painel + 15)
        y = eixo_y(svg, px, px + larg_painel - 10, y0, y1, vmax, int(vmax / 20), lambda v: f"{num(v, 0)}%",
                   "WAPE" if k == 0 else "")
        svg.texto(px + (larg_painel - 10) / 2, y0 - 14, nomes_conj[conj], 13.5, TINTA, "middle", "700")
        grupo = (larg_painel - 20) / len(recortes)
        for g, rec in enumerate(recortes):
            gx = px + 8 + g * grupo
            bw = (grupo - 14) / 3
            for m, (metodo, cor) in enumerate(metodos):
                d = idx.get((conj, rec, metodo))
                bx = gx + m * (bw + 2)
                if not d:
                    svg.texto(bx + bw / 2, y1 - 6, "n/d", 9, TINTA2, "middle")
                    continue
                v = float(d["wape_pct"])
                svg.ret(bx, y(v), bw, y1 - y(v), cor, d["origem"],
                        f"{nomes_conj[conj]}, {rec}: {metodo} WAPE {num(v)}% (viés {num(float(d['vies_pct']))}%, n={d['n_previsoes']})",
                        raio=2)
                if metodo == "Alfred":
                    svg.texto(bx + bw / 2, y(v) - 5, num(v), 10, TINTA, "middle", "700")
            svg.texto(gx + (grupo - 14) / 2, y1 + 17, "Todos" if rec == "todos" else f"Classe {rec}", 11, TINTA2, "middle")
    registrar(
        "03_backtest_wape",
        svg,
        "Mostra o erro da previsão (WAPE) do Alfred contra média móvel e ano anterior, por classe ABC. Conclusão: o Alfred "
        "perde em venda estável e sazonal e só vence em venda intermitente. Limitação: dados sintéticos; nenhuma loja real.",
        dados,
    )


# ------------------------------------------------------------------ 4. carga
def g04_carga() -> None:
    dados = ler("carga.csv")
    um = sorted((d for d in dados if d["processos"] == "1"), key=lambda d: int(d["usuarios"]))
    quatro = sorted((d for d in dados if d["processos"] == "4"), key=lambda d: int(d["usuarios"]))
    teto = float(dados[0]["teto_hospedagem_s"])
    ruptura = next((d for d in um if float(d["p95_s"]) > teto), None)
    niveis = [1, 5, 10, 25, 50, 100]
    medidos = {int(d["usuarios"]) for d in um}
    titulo = (
        f"Uma instância passa do teto de {num(teto, 0)} s com {ruptura['usuarios']} usuários simultâneos"
        if ruptura else f"Nenhum nível medido passou do teto de {num(teto, 0)} s"
    )
    vmax = max([float(d["p99_s"]) for d in um + quatro] + [teto])
    vmax = math.ceil(vmax / 100) * 100
    svg = Svg(
        titulo,
        "Latência (p50, p95, p99) por número de usuários simultâneos, planilha pequena, IA simulada em 6 s",
        f"Fonte: carga.csv — 1 processo: MEDIDO em {GERADO_EM} no código atual (visual/carga/); 4 processos: MEDIDO em "
        "06/12/2026 (auditoria).\nLocal, sem teto de tempo: na Vercel, tudo acima de 60 s seria erro. Níveis sem medição "
        "aparecem como 'não verificado'.",
    )
    x0, x1, y0, y1 = 90, 900, 120, 455
    y = eixo_y(svg, x0, x1, y0, y1, vmax, 5, lambda v: f"{num(v, 0)} s", "Latência")

    def x(u):
        return x0 + 20 + niveis.index(u) * (x1 - x0 - 40) / (len(niveis) - 1)

    for u in niveis:
        svg.texto(x(u), y1 + 18, f"{u}", 12, TINTA2, "middle")
        if u not in medidos:
            svg.texto(x(u), y1 - 10, "não verificado", 10.5, TINTA2, "middle")
    svg.texto(x1, y1 + 36, "usuários simultâneos →", 11, TINTA2, "end")
    svg.linha(x0, y(teto), x1, y(teto), CRITICO, 2, tracejado=True)
    svg.texto(x1, y(teto) - 6, f"Teto da hospedagem: {num(teto, 0)} s (LIDO)", 11.5, CRITICO, "end", "700")
    for campo, cor, nome in (("p50_s", S3, "p50"), ("p95_s", S1, "p95"), ("p99_s", S2, "p99")):
        pts = [(x(int(d["usuarios"])), y(float(d[campo]))) for d in um if int(d["usuarios"]) in niveis]
        if pts:
            svg.caminho(pts, cor, 2.5, dica=f"{nome}, 1 processo")
        for d in um:
            svg.ponto(x(int(d["usuarios"])), y(float(d[campo])), cor,
                      f"{d['usuarios']} usuários, 1 processo: {nome} {num(float(d[campo]))} s; erro {d['erro_pct']}%; "
                      f"CPU máx {d['cpu_pct_max']}%; memória {d['memoria_mb_max']} MB")
    for d in quatro:
        svg.ponto(x(int(d["usuarios"])), y(float(d["p95_s"])), NEUTRO,
                  f"{d['usuarios']} usuários, 4 processos (06/12): p95 {num(float(d['p95_s']))} s", r=5, vazio=True)
    if ruptura:
        rx, ry = x(int(ruptura["usuarios"])), y(float(ruptura["p95_s"]))
        svg.add(f'<circle cx="{rx:.1f}" cy="{ry:.1f}" r="11" fill="none" stroke="{CRITICO}" stroke-width="2"/>')
        svg.texto(rx - 16, ry - 14, f"Ruptura: p95 {num(float(ruptura['p95_s']))} s", 12, TINTA, "end", "700")
    if um:
        ult = um[-1]
        svg.texto(x(int(ult["usuarios"])) - 8, y(float(ult["p99_s"])) - 10, f"{num(float(ult['p99_s']), 0)} s", 11.5,
                  TINTA, "end", "700")
    if um and all(abs(float(d["p50_s"]) - float(d["p99_s"])) < 1 for d in um):
        svg.texto(x0 + 30, y0 + 20, "Com 1 processo, p50, p95 e p99 ficam iguais: os pedidos esperam em fila e terminam juntos.",
                  11.5, TINTA)
    svg.legenda([("p50 (1 processo)", S3, "linha"), ("p95 (1 processo)", S1, "linha"), ("p99 (1 processo)", S2, "linha"),
                 ("p95 com 4 processos (06/12)", NEUTRO, "linha")])
    registrar(
        "04_carga",
        svg,
        "Mostra a latência por número de usuários simultâneos com a IA simulada. Conclusão: os pedidos fazem fila na "
        "instância; acima do teto, a Vercel devolveria erro. Limitação: medido localmente, sem a Vercel real; erro 0% "
        "só porque o teste local não tem limite de tempo.",
        dados,
    )


# ------------------------------------------------------------------ 5. custo de IA
def g05_custo_ia() -> None:
    dados = ler("custo_ia.csv")
    porplano = defaultdict(dict)
    for d in dados:
        if d["item"] in ("uso médio por dia", "teto por plano"):
            porplano[d["plano"]][d["item"]] = d
    teto_padrao = next(d for d in dados if d["item"] == "teto padrão sem plano")
    svg = Svg(
        f"Sem teto por plano, uma conta pode gastar até US$ {num(float(teto_padrao['valor']), 2)}/dia de IA",
        "Esquerda: gasto médio por conta e teto (US$/dia). Direita: gasto de IA por mês conforme o número de contas",
        "Fonte: custo_ia.csv. Teto: LIDO (cota_ia.py e proposta por plano). Uso e custo por mensagem: HIPÓTESE "
        "(caracteres medidos ÷ 3,5 por token).\nCusto por chamada real: NÃO VERIFICADO (sem chave de teste). "
        "Câmbio US$ 1 = R$ 5,50 (HIPÓTESE). Gerado em " + GERADO_EM,
    )
    # painel esquerdo
    x0, x1, y0, y1 = 80, 400, 140, 460
    vmax = math.ceil(float(teto_padrao["valor"]) + 0.5)
    y = eixo_y(svg, x0, x1, y0, y1, vmax, 4, lambda v: f"US$ {num(v, 2)}", "US$ por conta por dia")
    planos = list(porplano)
    for i, plano in enumerate(planos):
        gx = x0 + 30 + i * 140
        for k, (item, cor) in enumerate((("uso médio por dia", S1), ("teto por plano", S2))):
            d = porplano[plano][item]
            v = float(d["valor"])
            svg.ret(gx + k * 52, y(v), 46, y1 - y(v), cor, d["origem"], f"{plano}: {item} US$ {num(v, 3)} ({d['origem']})",
                    raio=2)
            svg.texto(gx + k * 52 + 23, y(v) - 6, num(v, 2), 11, TINTA, "middle", "700")
        svg.texto(gx + 49, y1 + 18, plano, 12.5, TINTA, "middle", "600")
    tp = float(teto_padrao["valor"])
    svg.linha(x0, y(tp), x1, y(tp), CRITICO, 2, tracejado=True)
    svg.texto(x1, y(tp) - 6, f"Teto padrão US$ {num(tp, 2)} (LIDO)", 11, CRITICO, "end", "700")
    # painel direito
    expo = [d for d in dados if d["unidade"] == "R$/mês"]
    grupos = defaultdict(dict)
    for d in expo:
        contas = int(d["item"].split(" com ")[1].split(" ")[0])
        tipo = "médio" if d["item"].startswith("gasto médio") else ("teto Essencial" if "Essencial" in d["item"] else "teto padrão")
        grupos[contas][tipo] = d
    x0b, x1b = 520, 920
    vmaxb = max(float(d["valor"]) for d in expo)
    escala = 10 ** math.floor(math.log10(vmaxb))
    vmaxb = math.ceil(vmaxb / escala) * escala
    yb = eixo_y(svg, x0b, x1b, y0, y1, vmaxb, 5, lambda v: brl(v), "R$ por mês (todas as contas)")
    tipos = (("médio", S1, "Gasto médio (Essencial)"), ("teto Essencial", S2, "Teto Essencial"), ("teto padrão", S4, "Teto padrão"))
    for i, contas in enumerate(sorted(grupos)):
        gx = x0b + 20 + i * 130
        for k, (tipo, cor, nome) in enumerate(tipos):
            d = grupos[contas][tipo]
            v = float(d["valor"])
            svg.ret(gx + k * 36, yb(v), 32, y1 - yb(v), cor, d["origem"], f"{contas} contas — {nome}: {brl(v)}/mês ({d['origem']})",
                    raio=2)
        svg.texto(gx + 52, y1 + 18, f"{num(contas, 0)} contas", 12, TINTA, "middle", "600")
        v = float(grupos[contas]["teto padrão"]["valor"])
        svg.texto(gx + 2 * 36 + 16, yb(v) - 6, brl(v / 1000, 0) + " mil", 10.5, TINTA, "middle", "700")
    svg.legenda([("Uso médio (HIPÓTESE)", S1, "HIPOTESE"), ("Teto por plano (LIDO)", S2, "LIDO"),
                 ("Teto padrão US$ 2/dia × contas", S4, "HIPOTESE")])
    registrar(
        "05_custo_ia",
        svg,
        "Mostra o gasto de IA por conta e a exposição total por número de contas. Conclusão: o teto padrão de US$ 2/dia "
        "expõe R$ 990 mil/mês com 3.000 contas; o teto por plano reduz isso a 1/5. Limitação: nenhuma chamada real medida.",
        dados,
    )


# ------------------------------------------------------------------ 6. cascata
def g06_cascata() -> None:
    dados = ler("unit_economics.csv")
    cen = "apos_correcao_prompt"
    por = defaultdict(dict)
    for d in dados:
        if d["cenario"] == cen:
            por[d["plano"]][d["item"]] = d
    svg = Svg(
        "Depois da correção do prompt, o Pro deixa mais margem por assinante que o Essencial",
        "Cascata da margem bruta mensal por assinante (R$): preço menos IA, infraestrutura, taxa de pagamento e suporte",
        "Fonte: unit_economics.csv (de 03_unit_economics.csv, 09/12/2026). Preço, IA, infraestrutura e suporte: HIPÓTESE; "
        "taxa de pagamento: LIDA (terceiros).\nCenário: prompt só com resumo, uso típico. Gerado em " + GERADO_EM,
    )
    passos = [("preço", 1), ("custo de IA", -1), ("infraestrutura", -1), ("taxa de pagamento", -1), ("suporte", -1)]
    for k, plano in enumerate(("Essencial", "Pro")):
        p = por[plano]
        preco = float(p["preço"]["valor"])
        px0 = 80 + k * 445
        px1 = px0 + 400
        y0, y1 = 140, 450
        vmax = math.ceil(preco / 100) * 100
        y = eixo_y(svg, px0, px1, y0, y1, vmax, 5, lambda v: brl(v), "R$ por assinante por mês" if k == 0 else "")
        svg.texto((px0 + px1) / 2, y0 - 30, f"Plano {plano}", 14, TINTA, "middle", "700")
        barras = passos + [("margem bruta", 0)]
        bw = (px1 - px0 - 20) / len(barras) - 10
        acumulado = 0.0
        for i, (item, sinal) in enumerate(barras):
            d = p[item]
            v = float(d["valor"])
            bx = px0 + 12 + i * (bw + 10)
            if sinal == 1:
                topo, base, cor = v, 0, S1
                acumulado = v
            elif sinal == -1:
                topo, base, cor = acumulado, acumulado - v, S2
                acumulado -= v
            else:
                topo, base, cor = v, 0, S3
            svg.ret(bx, y(max(topo, base)), bw, abs(y(base) - y(topo)), cor, d["origem"],
                    f"{plano} — {item}: {brl(v, 2)} ({d['origem']})", raio=2)
            rotulo = brl(v) if sinal >= 0 else "−" + brl(v)
            svg.texto(bx + bw / 2, y(max(topo, base)) - 6, rotulo, 10.5, TINTA, "middle", "700")
            nome = {"preço": "Preço", "custo de IA": "IA", "infraestrutura": "Infra", "taxa de pagamento": "Pagto.",
                    "suporte": "Suporte", "margem bruta": "Margem"}[item]
            svg.texto(bx + bw / 2, y1 + 17, nome, 11, TINTA2, "middle")
        pct = float(p["margem bruta %"]["valor"])
        svg.texto((px0 + px1) / 2, y1 + 38, f"Margem bruta: {num(pct, 1)}% do preço (HIPÓTESE)", 12, TINTA, "middle", "600")
    svg.legenda([("Preço", S1, "HIPOTESE"), ("Custos", S2, "HIPOTESE"), ("Margem bruta", S3, "HIPOTESE")])
    registrar(
        "06_cascata_margem",
        svg,
        "Mostra como o preço vira margem bruta depois dos custos variáveis. Conclusão: o Essencial fica com cerca de 1/3 "
        "do preço e o Pro com 2/3. Limitação: preço, uso de IA e suporte são premissas; nada foi cobrado de cliente real.",
        [d for d in dados if d["cenario"] == cen],
    )


# ------------------------------------------------------------------ 7. tornado
def g07_tornado() -> None:
    dados = ler("unit_economics.csv")
    base = {(d["plano"], d["item"]): float(d["valor"]) for d in dados if d["cenario"] == "apos_correcao_prompt"
            and d["item"] in ("margem bruta %", "LTV/CAC")}
    sens = [d for d in dados if d["cenario"].startswith("sensibilidade")]
    svg = Svg(
        "Dobrar o churn ou o CAC derruba o LTV/CAC do Essencial para menos de 1",
        "Variação em relação ao cenário típico quando um fator dobra (o resto fica igual)",
        "Fonte: unit_economics.csv (03_unit_economics.csv, 09/12/2026). Tudo HIPÓTESE. Churn e CAC não mudam a margem "
        "bruta, só o LTV/CAC.\nCenário base: prompt só com resumo. Gerado em " + GERADO_EM,
    )
    paineis = (("margem bruta %", "Margem bruta (pontos percentuais)", lambda v: f"{num(v, 0)} p.p."),
               ("LTV/CAC", "LTV/CAC (variação absoluta)", lambda v: num(v, 1)))
    fatores = ["custo de IA x2", "churn x2", "CAC x2"]
    cores = {"Essencial": S1, "Pro": S2}
    for k, (item, nome, fmt) in enumerate(paineis):
        px0 = 200 + k * 400
        px1 = px0 + 330
        deltas = [float(d["valor"]) - base[(d["plano"], item)] for d in sens if d["item"] == item]
        lim = max(abs(v) for v in deltas) or 1
        lim = math.ceil(lim * 1.15)

        def x(v):
            return px0 + (v + lim) / (2 * lim) * (px1 - px0)

        svg.texto((px0 + px1) / 2, 120, nome, 13.5, TINTA, "middle", "700")
        for t in (-lim, -lim / 2, 0, lim / 2, lim):
            svg.linha(x(t), 135, x(t), 450, GRADE if t else EIXO)
            svg.texto(x(t), 468, fmt(t), 10.5, TINTA2, "middle")
        for i, fator in enumerate(fatores):
            yb = 150 + i * 100
            if k == 0:
                svg.texto(px0 - 20, yb + 30, fator, 13, TINTA, "end", "600")
            for j, plano in enumerate(("Essencial", "Pro")):
                d = next(s for s in sens if s["item"] == item and s["plano"] == plano and fator in s["cenario"])
                v = float(d["valor"])
                delta = v - base[(plano, item)]
                y = yb + j * 34
                svg.ret(min(x(0), x(delta)), y, abs(x(delta) - x(0)) or 1.5, 26, cores[plano], d["origem"],
                        f"{plano}, {fator}: {item} {num(base[(plano, item)], 2)} → {num(v, 2)}", raio=2)
                ancora = "start" if delta >= 0 else "end"
                desloc = 6 if delta >= 0 else -6
                svg.texto(x(delta) + desloc, y + 18, f"{plano}: {num(v, 1 if item == 'margem bruta %' else 2)}", 11, TINTA, ancora)
    svg.legenda([("Essencial", S1, "HIPOTESE"), ("Pro", S2, "HIPOTESE")])
    registrar(
        "07_tornado_sensibilidade",
        svg,
        "Mostra quanto margem bruta e LTV/CAC mudam se IA, churn ou CAC dobrarem. Conclusão: a IA em dobro tira 7 p.p. "
        "do Essencial; churn ou CAC em dobro o deixam abaixo de LTV/CAC 1. Limitação: todos os fatores são premissas.",
        sens,
    )


# ------------------------------------------------------------------ 8. projeção
def g08_projecao() -> None:
    dados = ler("projecao.csv")
    por = defaultdict(list)
    for d in dados:
        por[d["cenario"]].append(d)
    cores = {"conservador": S2, "base": S1, "otimista": S3}
    alvo = 50000
    chega = {c: next((int(d["mes"]) for d in v if int(d["assinantes"]) >= alvo), None) for c, v in por.items()}
    svg = Svg(
        "Só o cenário otimista chega a 50 mil assinantes em menos de 4 anos (tudo hipótese)",
        "Assinantes por mês em 3 cenários de crescimento líquido, com faixa de ±30%; escala logarítmica",
        "Fonte: projecao.csv — HIPÓTESE: 10 pilotos no mês 0 e crescimento líquido constante (8%, 15% e 25% ao mês). "
        "MRR = assinantes × ARPA da\nmistura de planos (ver tooltip). Nenhum dado de venda real; não use como previsão. "
        "Gerado em " + GERADO_EM,
    )
    x0, x1, y0, y1 = 90, 900, 120, 460
    lmin, lmax = 0, math.log10(100000)
    meses = max(int(d["mes"]) for d in dados)

    def x(m):
        return x0 + m / meses * (x1 - x0)

    def y(v):
        return y1 - (math.log10(max(v, 1)) - lmin) / (lmax - lmin) * (y1 - y0)

    for v in (1, 10, 100, 1000, 10000, 100000):
        svg.linha(x0, y(v), x1, y(v), GRADE)
        svg.texto(x0 - 8, y(v) + 4, num(v, 0), 11, TINTA2, "end")
    svg.texto(x0, y0 - 12, "Assinantes (log)", 11.5, TINTA2)
    for m in range(0, meses + 1, 12):
        svg.texto(x(m), y1 + 18, f"mês {m}", 11, TINTA2, "middle")
    for marco in (100, 1000, 3000, 10000, 15000, 50000):
        svg.linha(x0, y(marco), x1, y(marco), "#d9d9d9", 1, tracejado=False)
        if marco not in (100, 1000, 10000):
            svg.texto(x1 + 10, y(marco) + 4, num(marco, 0), 10, TINTA2)
    for c, linhas in por.items():
        cor = cores[c]
        alto = [(x(int(d["mes"])), y(float(d["faixa_alta"]))) for d in linhas]
        baixo = [(x(int(d["mes"])), y(float(d["faixa_baixa"]))) for d in reversed(linhas)]
        svg.caminho(alto + baixo, "none", 0, fechado=True, fill=cor, opac=0.10, dica=f"Faixa ±30% ({c})")
        svg.caminho([(x(int(d["mes"])), y(float(d["assinantes"]))) for d in linhas], cor, 2.5, tracejado=True,
                    dica=f"Cenário {c}")
        for d in linhas[::12]:
            svg.ponto(x(int(d["mes"])), y(float(d["assinantes"])), cor,
                      f"{c}, mês {d['mes']}: {num(float(d['assinantes']), 0)} assinantes; MRR {brl(float(d['mrr_brl']))} "
                      f"(HIPÓTESE)", r=4)
        fim = linhas[-1]
        if chega[c] is not None:
            svg.texto(x(chega[c]), y(alvo) - 26, f"{c}: 50 mil no mês {chega[c]}", 11.5, TINTA, "middle", "700")
    fins = [f"{c} {num(float(v[-1]['assinantes']), 0)}" for c, v in por.items() if chega[c] is None]
    if fins:
        svg.texto(x1 - 4, y(3) , f"No mês 60: {' · '.join(fins)} (não chegam a 50 mil)", 11.5, TINTA, "end", "700")
    svg.legenda([(f"{c.capitalize()} (+{int(float(v[0]['crescimento_liquido_mensal']) * 100)}%/mês)", cores[c],
                  "linha_tracejada") for c, v in por.items()] + [("Faixa ±30%", NEUTRO, "HIPOTESE")])
    registrar(
        "08_projecao_mrr",
        svg,
        "Mostra a evolução de assinantes (e MRR, na dica) em 3 cenários. Conclusão: com crescimento líquido de 8%/mês, "
        "50 mil não chega em 5 anos. Limitação: 100% HIPÓTESE; sem nenhum cliente pagante para calibrar.",
        dados[::6],
    )


# ------------------------------------------------------------------ 9. gargalos
def g09_gargalos() -> None:
    dados = ler("escala.csv")
    svg = Svg(
        "O primeiro gargalo (tempo de 60 s sem fila) já trava o degrau de 100 assinantes",
        "O que quebra primeiro em cada degrau de assinantes, com MRR e margem bruta estimados",
        "Fonte: escala.csv. Gargalo de 100: MEDIDO (teste de carga). Demais gargalos, MRR e margem: HIPÓTESE (mistura de "
        "30% Pro; custos de 03_unit_economics;\ninfra de 05_plano_escala até 3.000 e R$ 10/conta acima). Gerado em "
        + GERADO_EM,
    )
    n = len(dados)
    x0, x1, ylinha = 70, 890, 165
    svg.linha(x0, ylinha, x1, ylinha, EIXO, 3)
    passo = (x1 - x0) / (n - 1)
    for i, d in enumerate(dados):
        cx = x0 + i * passo
        medido = solido(d["origem_gargalo"])
        cor = CRITICO if medido else SERIO
        svg.ponto(cx, ylinha, cor, f"{d['assinantes']} assinantes", r=9, vazio=not medido)
        svg.texto(cx, ylinha - 22, num(float(d["assinantes"]), 0), 15, TINTA, "middle", "700")
        bx, bw, by, bh = cx - 66, 132, 195, 215
        tracejado = "" if medido else 'stroke-dasharray="6 4"'
        svg.add(
            f'<rect x="{bx:.1f}" y="{by}" width="{bw}" height="{bh}" rx="6" fill="{FUNDO}" stroke="{cor}" '
            f'stroke-width="2" {tracejado}><title>{esc(d["primeiro_gargalo"])}</title></rect>'
        )
        svg.texto(cx, by + 20, "MEDIDO" if medido else "HIPÓTESE", 10.5, cor, "middle", "700")
        palavras, atual, linhas = d["primeiro_gargalo"].split(), "", []
        for p in palavras:
            if len(atual + " " + p) > 17:
                linhas.append(atual)
                atual = p
            else:
                atual = (atual + " " + p).strip()
        linhas.append(atual)
        for k, t in enumerate(linhas[:5]):
            svg.texto(cx, by + 44 + k * 17, t, 12, TINTA, "middle", "600")
        svg.texto(cx, by + bh - 40, f"MRR {brl(float(d['mrr_brl']) / 1000, 0)} mil", 11, TINTA2, "middle")
        svg.texto(cx, by + bh - 22, f"margem {num(float(d['margem_bruta_pct']), 0)}%", 11, TINTA2, "middle")
    svg.legenda([("Gargalo medido", CRITICO, "linha"), ("Gargalo hipotético", SERIO, "linha_tracejada")])
    registrar(
        "09_gargalos_escala",
        svg,
        "Mostra o primeiro gargalo técnico de cada degrau, de 100 a 50 mil assinantes. Conclusão: o degrau de 100 já "
        "esbarra no tempo de 60 s (medido); os demais são hipóteses a testar. Limitação: só o 1º degrau tem medição.",
        dados,
    )


# ------------------------------------------------------------------ 10. riscos
def g10_riscos() -> None:
    dados = ler("riscos.csv")
    svg = Svg(
        "Previsão pior que o ERP do cliente é o risco mais alto (probabilidade 4, impacto 5)",
        "Matriz de risco: probabilidade × impacto (1 a 5); a cor do fundo sobe com o produto dos dois",
        "Fonte: riscos.csv — HIPÓTESE: classificação de 05_plano_escala (baixa=2, média=3, alta=4; crítico=5) e do "
        "00_VEREDITO.\nMitigação de cada risco na tabela do dashboard. Gerado em " + GERADO_EM,
    )
    x0, y0, cel = 110, 100, 72
    rampa = ["#f3f8fe", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced"]
    for p in range(1, 6):
        for i in range(1, 6):
            nivel = min(4, (p * i - 1) // 5)
            svg.add(f'<rect x="{x0 + (i - 1) * cel}" y="{y0 + (5 - p) * cel}" width="{cel - 2}" height="{cel - 2}" '
                    f'fill="{rampa[nivel]}"/>')
    for k in range(1, 6):
        svg.texto(x0 + (k - 1) * cel + cel / 2, y0 + 5 * cel + 16, str(k), 12, TINTA2, "middle")
        svg.texto(x0 - 10, y0 + (5 - k) * cel + cel / 2 + 4, str(k), 12, TINTA2, "end")
    svg.texto(x0 + 2.5 * cel, y0 + 5 * cel + 36, "Impacto", 12.5, TINTA2, "middle")
    svg.add(f'<text x="{x0 - 40}" y="{y0 + 2.5 * cel}" font-size="12.5" fill="{TINTA2}" text-anchor="middle" '
            f'transform="rotate(-90 {x0 - 40} {y0 + 2.5 * cel})">Probabilidade</text>')
    ocup = defaultdict(int)
    ordenados = sorted(enumerate(dados, 1), key=lambda t: -int(t[1]["probabilidade"]) * int(t[1]["impacto"]))
    for n, d in enumerate(dados, 1):
        p, i = int(d["probabilidade"]), int(d["impacto"])
        k = ocup[(p, i)]
        ocup[(p, i)] += 1
        cx = x0 + (i - 1) * cel + 20 + (k % 2) * 30
        cy = y0 + (5 - p) * cel + 22 + (k // 2) * 28
        svg.add(f'<circle cx="{cx}" cy="{cy}" r="12" fill="{TINTA}" stroke="{FUNDO}" stroke-width="2">'
                f'<title>{esc(d["risco"])} — prob. {p}, impacto {i}. Mitigação: {esc(d["mitigacao"])}</title></circle>')
        svg.texto(cx, cy + 4.5, str(n), 12, "#ffffff", "middle", "700")
    lx = x0 + 5 * cel + 50
    svg.texto(lx, 118, "Riscos (do maior para o menor)", 13, TINTA, peso="700")
    for j, (n, d) in enumerate(ordenados):
        y = 146 + j * 34
        svg.add(f'<circle cx="{lx + 10}" cy="{y - 4}" r="10" fill="{TINTA}"/>')
        svg.texto(lx + 10, y, str(n), 11, "#ffffff", "middle", "700")
        svg.texto(lx + 28, y, d["risco"], 12.5, TINTA, peso="600")
        svg.texto(lx + 28, y + 15, f"P{d['probabilidade']} × I{d['impacto']} · {d['mitigacao']}", 10.5, TINTA2)
    registrar(
        "10_matriz_risco",
        svg,
        "Mostra os riscos nomeados por probabilidade e impacto. Conclusão: os três mais altos são previsão pior que o "
        "ERP, ERP lançar recurso igual e instabilidade sob carga. Limitação: as notas são julgamento meu (HIPÓTESE).",
        dados,
    )


# ------------------------------------------------------------------ 11. Gantt
def g11_gantt() -> None:
    dados = ler("roadmap.csv")
    apto = [d for d in dados if d["fase"] != "escala"]
    escala_ = [d for d in dados if d["fase"] == "escala"]
    d0 = date.fromisoformat(apto[0]["inicio"])
    dfim = date.fromisoformat(apto[-1]["fim"])
    svg = Svg(
        f"Ficar apto leva até {dfim.strftime('%d/%m/%Y')} se 1 pessoa fizer tudo em série",
        "Roadmap para ficar apto (14 itens, com o portão que destrava) e degraus de escala com os gatilhos de avanço",
        "Fonte: roadmap.csv — esforço LIDO de 04_plano_ficar_apto (ponto médio); datas em série a partir de 10/12/2026 e "
        "durações dos degraus: HIPÓTESE.\nItens 4 e 5 feitos em 09/12 (5 com falha aberta). Gerado em " + GERADO_EM,
        altura=720,
    )
    x0, x1, y0 = 360, 920, 110
    total = (dfim - d0).days + 1

    def x(dt):
        return x0 + (dt - d0).days / total * (x1 - x0)

    for k in range(0, total + 1, 7):
        dt = date.fromordinal(d0.toordinal() + k)
        svg.linha(x(dt), y0, x(dt), y0 + len(apto) * 26, GRADE)
        svg.texto(x(dt), y0 - 6, dt.strftime("%d/%m"), 10.5, TINTA2, "middle")
    for i, d in enumerate(apto):
        y = y0 + 6 + i * 26
        ini, fim = date.fromisoformat(d["inicio"]), date.fromisoformat(d["fim"])
        feito = d["status"].startswith("feito")
        cor = BOM if feito else (S1 if d["fase"] == "piloto" else S2)
        svg.texto(x0 - 10, y + 13, f"{d['id']}. {d['item'][:44]}{'…' if len(d['item']) > 44 else ''}", 11.5, TINTA, "end")
        svg.ret(x(ini), y, max(x(fim + timedelta(days=1)) - x(ini), 4), 18, cor, d["origem"],
                f"{d['item']} ({d['portao']}): {d['inicio']} a {d['fim']}, {d['esforco_dias']} d — {d['status']}", raio=3)
        dx = x(fim) + 18
        if dx > x1 - 30:
            svg.texto(x(ini) - 4, y + 13, d["portao"], 10, TINTA2, "end")
        else:
            svg.texto(dx, y + 13, d["portao"], 10, TINTA2)
        if d["gatilho"]:
            svg.linha(x0 - 340, y + 22, x1, y + 22, CRITICO, 1.5, tracejado=True)
            ultimo = d is apto[-1]
            if ultimo:
                svg.texto(40, y + 36, f"▲ Gatilho: {d['gatilho']}", 11.5, CRITICO, peso="700")
            else:  # acima da linha, à direita, curto para não encostar na barra 9
                svg.texto(x1, y + 17, f"▲ {d['gatilho']}", 10.5, CRITICO, "end", "700")
    # degraus
    yb = y0 + len(apto) * 26 + 70
    svg.texto(40, yb - 18, "Plano de escala (só começa depois do item 14)", 13, TINTA, peso="700")
    e0 = date.fromisoformat(escala_[0]["inicio"])
    e1 = date.fromisoformat(escala_[-1]["fim"])
    tot = (e1 - e0).days

    def xe(dt):
        return x0 + (dt - e0).days / tot * (x1 - x0)

    svg.texto(xe(e0), yb - 4, e0.strftime("%m/%Y"), 10.5, TINTA2, "start")
    for ano in range(e0.year, e1.year + 1):
        dt = date(ano, 1, 1)
        if e0 < dt <= e1:
            svg.linha(xe(dt), yb, xe(dt), yb + 3 * 34, GRADE)
            svg.texto(xe(dt), yb - 4, str(ano), 10.5, TINTA2, "middle")
    for i, d in enumerate(escala_):
        y = yb + 6 + i * 34
        ini, fim = date.fromisoformat(d["inicio"]), date.fromisoformat(d["fim"])
        svg.texto(x0 - 10, y + 13, d["item"], 12, TINTA, "end", "600")
        svg.ret(xe(ini), y, xe(fim) - xe(ini), 18, S3, d["origem"], f"{d['item']}: {d['inicio']} a {d['fim']}", raio=3)
        svg.texto(x0 - 10, y + 28, f"avança se: {d['gatilho']}", 10, TINTA2, "end")
    svg.legenda([("Até o piloto", S1, "HIPOTESE"), ("Até vender", S2, "HIPOTESE"), ("Feito em 09/12", BOM, "LIDO"),
                 ("Degrau de escala", S3, "HIPOTESE")])
    registrar(
        "11_gantt_roadmap",
        svg,
        "Mostra a sequência dos 14 itens para ficar apto e os 3 degraus de escala. Conclusão: piloto em cerca de 3 "
        "semanas e venda em cerca de 5 semanas, com 1 pessoa. Limitação: datas são HIPÓTESE; jurídico e lojistas não "
        "estão no prazo.",
        dados,
    )


# ------------------------------------------------------------------ 12. funil
def g12_funil() -> None:
    dados = ler("funil.csv")
    svg = Svg(
        "Nenhuma etapa do funil de ativação foi medida; o abandono provável está na planilha",
        "Etapas do cliente novo até a 1ª recomendação; barras vazias = não verificado, ⚠ = abandono provável (HIPÓTESE)",
        "Fonte: funil.csv — etapas LIDAS no código (02_portoes_aptidao, G10). Nenhum usuário real: as taxas de conversão "
        "são NÃO VERIFICADAS.\nPara medir: 3 lojistas cronometrados, sem ajuda. Gerado em " + GERADO_EM,
    )
    x0, x1, y0 = 330, 900, 120
    alt = 50
    for i, d in enumerate(dados):
        y = y0 + i * (alt + 12)
        recuo = i * 22
        svg.texto(x0 - 12, y + alt / 2 + 5, f"{d['etapa']}. {d['nome']}", 12.5, TINTA, "end", "600")
        svg.add(
            f'<rect x="{x0 + recuo}" y="{y}" width="{x1 - x0 - 2 * recuo}" height="{alt}" rx="4" fill="{FUNDO}" '
            f'stroke="{NEUTRO}" stroke-width="1.5" stroke-dasharray="5 4"><title>{esc(d["nome"])}: conversão não '
            f"verificada</title></rect>"
        )
        svg.texto(x0 + recuo + 14, y + alt / 2 + 5, "não verificado", 12, TINTA2)
        if d["abandono_provavel"]:
            svg.texto(x1 - recuo - 10, y + alt / 2 + 5, f"⚠ {d['abandono_provavel']}", 11.5, "#8a5a00", "end", "700")
    svg.legenda([("Conversão não verificada", NEUTRO, "linha_tracejada"), ("⚠ Abandono provável (HIPÓTESE)", "#8a5a00", "linha")])
    registrar(
        "12_funil_ativacao",
        svg,
        "Mostra as 6 etapas do cliente novo até a primeira recomendação. Conclusão: os pontos de abandono prováveis são "
        "o cartão antes do valor e a planilha de fornecedores. Limitação: nenhuma taxa medida; só o fluxo foi lido no código.",
        dados,
    )


# ------------------------------------------------------------------ dashboard
def indicadores() -> list[tuple[str, str, str]]:
    portoes = ler("portoes.csv")
    abertos = sum(1 for d in portoes if d["bloqueante"] == "sim" and d["status"] != "PASSOU")
    total = sum(1 for d in portoes if d["bloqueante"] == "sim")
    pil = [float(d["nota"]) for d in ler("pilares.csv") if not d["subcriterio"]]
    passou = sum(1 for d in portoes if d["status"] == "PASSOU")
    nota = (sum(pil) / len(pil) / 10 * 0.7 + passou / len(portoes) * 0.3) * 100
    custo = ler("custo_ia.csv")
    uso = next(d for d in custo if d["item"] == "uso médio por dia" and d["plano"] == "Essencial")
    ue = ler("unit_economics.csv")
    margem = next(d for d in ue if d["plano"] == "Essencial" and d["cenario"] == "apos_correcao_prompt"
                  and d["item"] == "margem bruta %")
    margem_pro = next(d for d in ue if d["plano"] == "Pro" and d["cenario"] == "apos_correcao_prompt"
                      and d["item"] == "margem bruta %")
    carga = [d for d in ler("carga.csv") if d["processos"] == "1"]
    dentro = [int(d["usuarios"]) for d in carga if float(d["p95_s"]) <= float(d["teto_hospedagem_s"])]
    return [
        ("Nota geral", f"{num(nota, 0)}/100", "LIDO: fórmula do 00_VEREDITO (pilares × 70% + portões × 30%)"),
        ("Bloqueios abertos", f"{abertos} de {total}", "LIDO: portões bloqueantes em FALHOU ou NÃO VERIFICADO"),
        ("Custo de IA por conta", f"US$ {num(float(uso['valor']), 2)}/dia",
         "HIPÓTESE: Essencial, 5 mensagens/dia; chamada real NÃO VERIFICADA"),
        ("Margem bruta", f"{num(float(margem['valor']), 0)}% · {num(float(margem_pro['valor']), 0)}%",
         "HIPÓTESE: Essencial · Pro, após a correção do prompt"),
        ("Capacidade comprovada", f"{max(dentro) if dentro else 0} simultâneos",
         "MEDIDO: maior nível com p95 ≤ 60 s, 1 instância, IA simulada"),
    ]


def dashboard() -> None:
    cards = "".join(
        f'<div class="kpi"><div class="rot">{esc(r)}</div><div class="val">{esc(v)}</div><div class="org">{esc(o)}</div></div>'
        for r, v, o in indicadores()
    )
    secoes = []
    for g in GRAFICOS:
        cab = list(g["tabela"][0].keys()) if g["tabela"] else []
        linhas = "".join("<tr>" + "".join(f"<td>{esc(l[c])}</td>" for c in cab) + "</tr>" for l in g["tabela"][:80])
        secoes.append(
            f'<section id="{g["arquivo"]}"><div class="grafico">{g["svg"]}</div>'
            f'<p class="leg">{esc(g["legenda"])}</p>'
            f'<details><summary>Ver dados (tabela)</summary><div class="tab"><table><thead><tr>'
            + "".join(f"<th>{esc(c)}</th>" for c in cab)
            + f"</tr></thead><tbody>{linhas}</tbody></table></div></details></section>"
        )
    indice = "".join(f'<a href="#{g["arquivo"]}">{esc(g["arquivo"][:2])}</a>' for g in GRAFICOS)
    pagina = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Alfred IA: Avaliação comercial — dashboard</title>
<style>
body{{margin:0;background:#f9f9f9;color:{TINTA};font-family:{FONTE}}}
header{{padding:24px 32px 8px}} h1{{margin:0 0 4px;font-size:24px}} .sub{{color:{TINTA2};margin:0 0 12px}}
.aviso{{background:#fff7e0;border:1px solid #f2d48a;padding:10px 14px;border-radius:6px;font-size:13.5px;max-width:1040px}}
.kpis{{display:flex;gap:12px;flex-wrap:wrap;padding:12px 32px}}
.kpi{{background:#fff;border:1px solid rgba(11,11,11,.1);border-radius:8px;padding:12px 16px;min-width:170px;flex:1}}
.rot{{font-size:12.5px;color:{TINTA2}}} .val{{font-size:26px;font-weight:700;margin:4px 0}} .org{{font-size:11px;color:{TINTA2}}}
nav{{padding:4px 32px}} nav a{{margin-right:10px;color:#1757ac;font-size:13px}}
section{{background:#fff;margin:16px 32px;padding:12px;border-radius:8px;border:1px solid rgba(11,11,11,.08);max-width:1000px}}
.grafico svg{{width:100%;height:auto}} .leg{{font-size:13.5px;margin:6px 8px}}
details{{margin:4px 8px;font-size:12.5px}} .tab{{overflow:auto;max-height:320px}}
table{{border-collapse:collapse;font-variant-numeric:tabular-nums}} td,th{{border-bottom:1px solid #e7e7e7;padding:3px 8px;text-align:left;white-space:nowrap}}
</style></head><body>
<header><h1>Alfred IA: Avaliação comercial</h1>
<p class="sub">Veredito da avaliação de 07/12/2026: <b>INAPTO para comercializar</b>. Passe o mouse nas marcas para ver os valores.</p>
<div class="aviso">Regra de leitura: marcas <b>sólidas</b> = MEDIDO ou LIDO; <b>hachuradas ou tracejadas</b> = HIPÓTESE ou SIMULADO;
<b>vazio com "não verificado"</b> = dado inexistente. Todos os números vêm de <code>visual/dados/*.csv</code>. Dados sempre fictícios.
As mudanças de código de 09/12/2026 (prompt enxuto, teto de IA por plano, memória por loja) não foram reavaliadas pelos portões.</div></header>
<div class="kpis">{cards}</div><nav>Gráficos: {indice}</nav>
{"".join(secoes)}
<footer style="padding:16px 32px;color:{TINTA2};font-size:12px">Gerado por visual/gerar_graficos.py em {GERADO_EM}.</footer>
</body></html>"""
    (AQUI / "dashboard.html").write_text(pagina, encoding="utf-8")
    legendas = "\n".join(f"- **{g['arquivo']}** — {g['titulo']}. {g['legenda']}" for g in GRAFICOS)
    (SAIDA / "LEGENDAS.md").write_text("# Legendas dos gráficos\n\n" + legendas + "\n", encoding="utf-8")


if __name__ == "__main__":
    for f in (g01_radar, g02_portoes, g03_backtest, g04_carga, g05_custo_ia, g06_cascata, g07_tornado, g08_projecao,
              g09_gargalos, g10_riscos, g11_gantt, g12_funil):
        f()
    dashboard()
    print(f"{len(GRAFICOS)} gráficos em {SAIDA}; dashboard em {AQUI / 'dashboard.html'}")
