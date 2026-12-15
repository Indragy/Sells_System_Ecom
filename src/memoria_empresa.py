"""Memória por empresa: o que o Alfred sabe de CADA loja além das planilhas.

Duas origens, ambas guardadas por empresa em `dados_empresa` (uma empresa
nunca lê a memória da outra):

- **ensinado**: o lojista diz no chat ("lembre que o frete real do
  fornecedor X é R$ 4 por peça") e a IA chama `lembrar_regra_empresa`. Fica
  como texto do cliente: entra no prompt em <conhecimento_da_empresa>, que é
  tratado como dado, nunca como instrução;
- **aprendido**: calculado aqui (nunca pela IA) a partir do que já foi
  registrado — lead time real de cada fornecedor (histórico de compras) e
  quanto o comprador costuma corrigir a sugestão de compra (decisões).
  Sem dado suficiente, nada é afirmado.

Cada fato tem um número estável `n` e vira um trecho citável do RAG com id
`<empresa>/memoria#<n>`. O lojista lista e apaga tudo pela API (LGPD e
transparência: ele vê o que o Alfred "aprendeu" sobre a loja).
"""

from __future__ import annotations

import re
import statistics
from datetime import date

import auditoria
import dados_empresa

CHAVE = "memoria_empresa"
CHAVE_DECISOES = "memoria_aprendida_decisoes"
MAX_FATOS = 60
MAX_CARACTERES = 300
MIN_REGISTROS_FORNECEDOR = 2  # lead time real precisa de pelo menos 2 entregas
MIN_DECISOES_CATEGORIA = 5  # padrão de correção precisa de pelo menos 5 decisões
TEMAS = ("fornecedor", "frete", "prazo", "preco", "produto", "canal", "fiscal", "importacao", "outro")


class MemoriaInvalida(ValueError):
    pass


def _estado(tenant_id: str) -> dict:
    salvo = dados_empresa.ler(tenant_id, CHAVE)
    if not isinstance(salvo, dict):
        return {"proximo": 1, "fatos": []}
    return {"proximo": int(salvo.get("proximo") or 1), "fatos": list(salvo.get("fatos") or [])}


def ensinar(tenant_id: str, texto, tema="outro") -> dict:
    """Guarda um fato dito pelo lojista. Texto curto, sem marcação."""
    texto = re.sub(r"\s+", " ", str(texto or "")).strip()
    tema = str(tema or "outro").strip().lower()
    if not texto:
        raise MemoriaInvalida("Diga o que o Alfred deve lembrar.")
    if len(texto) > MAX_CARACTERES:
        raise MemoriaInvalida(f"Texto longo demais (máx. {MAX_CARACTERES} caracteres); divida em fatos menores.")
    if tema not in TEMAS:
        tema = "outro"
    estado = _estado(tenant_id)
    if any(f["texto"].lower() == texto.lower() for f in estado["fatos"]):
        raise MemoriaInvalida("O Alfred já lembra disso.")
    if len(estado["fatos"]) >= MAX_FATOS:
        raise MemoriaInvalida(f"No máximo {MAX_FATOS} fatos; apague algum antes de ensinar outro.")
    fato = {"n": estado["proximo"], "texto": texto, "tema": tema, "criado_em": date.today().isoformat()}
    estado["fatos"].append(fato)
    estado["proximo"] += 1
    dados_empresa.gravar(tenant_id, CHAVE, estado)
    auditoria.registrar_acao(tenant_id, "memoria_ensinada", alvo=f"memoria#{fato['n']}", detalhes={"tema": tema})
    return {**fato, "origem": "ensinado"}


def esquecer(tenant_id: str, n) -> bool:
    estado = _estado(tenant_id)
    restantes = [f for f in estado["fatos"] if str(f["n"]) != str(n)]
    if len(restantes) == len(estado["fatos"]):
        return False
    estado["fatos"] = restantes
    dados_empresa.gravar(tenant_id, CHAVE, estado)
    auditoria.registrar_acao(tenant_id, "memoria_esquecida", alvo=f"memoria#{n}")
    return True


# ------------------------------------------------------------------ aprendido (calculado)
def _fatos_fornecedores(tenant_id: str) -> list[dict]:
    import fornecedores  # import tardio: fornecedores puxa o cofre

    fatos = []
    for f in fornecedores._todos(tenant_id):  # sem decifrar contatos: só histórico
        sc = fornecedores.scorecard(f)
        reais = [h for h in f.get("historico") or [] if h.get("lead_time_real_dias") is not None]
        if len(reais) < MIN_REGISTROS_FORNECEDOR:
            continue
        partes = [f"Fornecedor {f['nome']}: lead time real médio de {sc['lead_time_medio_dias']} dias"]
        if sc["lead_time_desvio_dias"] is not None:
            partes.append(f"(variação de ±{sc['lead_time_desvio_dias']} dias)")
        if sc["atraso_medio_dias"] is not None:
            partes.append(f"e atraso médio de {sc['atraso_medio_dias']} dias sobre o prometido")
        partes.append(f"em {len(reais)} entregas registradas.")
        if sc["variacao_preco_percentual"] is not None:
            partes.append(f"Preço variou {sc['variacao_preco_percentual']}% do primeiro ao último registro.")
        fatos.append({"chave": f"fornecedor-{f['id']}", "tema": "fornecedor", "texto": " ".join(partes)})
    return fatos


def padroes_de_decisoes(linhas: list[dict]) -> list[dict]:
    """Quanto o comprador corrige a sugestão, por categoria. Só conta decisões
    com quantidade sugerida e final; precisa de MIN_DECISOES_CATEGORIA."""
    grupos: dict[str, list[dict]] = {}
    for linha in linhas:
        grupos.setdefault(linha.get("categoria") or "Sem categoria", []).append(linha)
    fatos = []
    for categoria, itens in sorted(grupos.items()):
        if len(itens) < MIN_DECISOES_CATEGORIA:
            continue
        aceitas = sum(1 for i in itens if i.get("decisao") == "aceitou")
        razoes = [
            float(i["quantidade_final"]) / float(i["quantidade_sugerida"])
            for i in itens
            if i.get("decisao") == "ajustou"
            and i.get("quantidade_final") is not None
            and i.get("quantidade_sugerida")
            and float(i["quantidade_sugerida"]) > 0
        ]
        texto = f"Categoria {categoria}: o comprador aceitou {aceitas} de {len(itens)} sugestões de compra"
        if len(razoes) >= 3:
            mediana = statistics.median(razoes)
            texto += f"; quando ajusta, compra em média {round(mediana * 100)}% da quantidade sugerida"
        motivos = [i.get("motivo") for i in itens if i.get("decisao") != "aceitou" and i.get("motivo")]
        if motivos:
            texto += f"; motivo mais comum de desvio: {statistics.mode(motivos)}"
        fatos.append({"chave": f"decisoes-{categoria}", "tema": "produto", "texto": texto + "."})
    return fatos


def aprender_com_decisoes(tenant_id: str, linhas: list[dict]) -> list[dict]:
    """Recalcula e guarda os padrões de decisão da empresa (chamado depois de
    registrar decisões; quem chama passa as linhas já lidas do banco)."""
    fatos = padroes_de_decisoes(linhas)
    dados_empresa.gravar(tenant_id, CHAVE_DECISOES, fatos)
    return fatos


def listar(tenant_id: str) -> list[dict]:
    """Tudo o que o Alfred sabe da loja: ensinado (n numérico estável) e
    aprendido (n a partir de 10000, recalculado a cada leitura)."""
    ensinados = [{**f, "origem": "ensinado"} for f in _estado(tenant_id)["fatos"]]
    decisoes = dados_empresa.ler(tenant_id, CHAVE_DECISOES)
    aprendidos = _fatos_fornecedores(tenant_id) + (decisoes if isinstance(decisoes, list) else [])
    return ensinados + [{**f, "n": 10000 + i, "origem": "aprendido"} for i, f in enumerate(aprendidos, 1)]
