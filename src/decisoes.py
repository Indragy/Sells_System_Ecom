"""
Registro das decisões do comprador (Fase 2 do Alfred).

Cada sugestão do Alfred é guardada junto com o que o comprador decidiu de
fato (aceitou / ajustou / recusou / adiou, quantidade e fornecedor finais,
motivo) e, depois do período, com o resultado real (vendeu / rompeu /
sobrou) — base de avaliação, de RAG e, no futuro, de fine-tuning. NADA
aqui treina modelo: só registra, compara e exporta.

Tolerância a falha (banco pausado/indisponível): `registrar` NUNCA levanta
exceção por causa do banco e nunca perde a sugestão em silêncio — devolve
os registros não gravados em `pendentes`, com um aviso, para quem chamou
(a API -> o navegador) enfileirar e reenviar depois (`/api/decisoes/reenviar`).
O upsert é idempotente por (tenant_id, analise_id, sku), então reenviar
o mesmo registro duas vezes não duplica nada.

Privacidade: os dados pertencem ao cliente (`tenant_id`). Não se grava
nome, CPF, endereço ou outro dado pessoal de cliente final: o snapshot do
contexto só leva campos de uma lista branca (números de estoque/previsão/
compra), o comentário livre passa por um filtro que remove CPF/CNPJ,
e-mail, telefone e CEP, e quem decidiu é gravado como pseudônimo (hash).

Todo número (taxa de aceitação, erro de previsão, resultado do período) é
calculado aqui, em Python determinístico — a IA nunca calcula nada disso.
"""
from __future__ import annotations

import hashlib
import os
import re
import subprocess
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

DECISOES = ("aceitou", "ajustou", "recusou", "adiou")
MOTIVOS = (
    "preco",
    "prazo",
    "fornecedor",
    "orcamento",
    "promocao_planejada",
    "demanda_diferente_da_prevista",
    "outro",
)
ROTULOS_MOTIVOS = {
    "preco": "Preço",
    "prazo": "Prazo",
    "fornecedor": "Fornecedor",
    "orcamento": "Orçamento",
    "promocao_planejada": "Promoção planejada",
    "demanda_diferente_da_prevista": "Demanda diferente da prevista",
    "outro": "Outro",
}
# Decisões que exigem pelo menos um motivo (o "porquê" de não seguir a
# sugestão é justamente o dado mais valioso para melhorar o modelo).
DECISOES_QUE_EXIGEM_MOTIVO = ("ajustou", "recusou")

TENANT_PADRAO = "padrao"
TIMEOUT_BANCO_SEGUNDOS = 5  # banco pausado não pode travar a resposta da API
TAMANHO_MAXIMO_COMENTARIO = 500

# Lista branca do snapshot: só números e rótulos operacionais do SKU.
CAMPOS_CONTEXTO = (
    "produto",
    "categoria",
    "estoque_atual",
    "estoque_minimo",
    "estoque_minimo_origem",
    "velocidade_referencia",
    "velocidade_media_movel",
    "fonte_velocidade",
    "previsao_periodo_dias",
    "previsao_periodo",
    "previsao_pessimista",
    "previsao_otimista",
    "confianca_previsao",
    "metodo_previsao",
    "justificativa_previsao",
    "fatores_aplicados",
    "avisos_previsao",
    "cobertura_dias",
    "data_estimada_ruptura",
    "lead_time_dias",
    "ponto_pedido",
    "fornecedor_recomendado",
    "quantidade_sugerida",
    "quantidade_minima_pedido",
    "custo_unitario",
    "custo_estimado_compra",
    "urgencia",
    "margem_estimada",
)


class DecisaoInvalida(ValueError):
    """Item de decisão inconsistente (mensagem diz qual SKU e por quê)."""


@dataclass
class ResultadoRegistro:
    registrados: int
    pendentes: list[dict] = field(default_factory=list)
    aviso: str | None = None


# ---------------------------------------------------------------------------
# Identificação: tenant, versão, usuário
# ---------------------------------------------------------------------------


def tenant_atual() -> str:
    return os.environ.get("ALFRED_TENANT_ID", "").strip() or TENANT_PADRAO


@lru_cache(maxsize=1)
def versao_alfred() -> str:
    """Commit do código em execução: `VERCEL_GIT_COMMIT_SHA` no deploy,
    `git rev-parse` localmente, ou "desconhecida"."""
    sha = os.environ.get("VERCEL_GIT_COMMIT_SHA", "").strip()
    if sha:
        return sha[:12]
    try:
        saida = subprocess.run(
            ["git", "rev-parse", "--short=12", "HEAD"],
            cwd=Path(__file__).resolve().parent,
            capture_output=True,
            text=True,
            timeout=2,
            check=True,
        )
        return saida.stdout.strip() or "desconhecida"
    except (OSError, subprocess.SubprocessError):
        return "desconhecida"


def pseudonimizar_usuario(identificador: str | None, tenant_id: str) -> str:
    """Pseudônimo estável do usuário (hash com o tenant): o mesmo navegador/
    apelido gera sempre o mesmo id, mas o id não revela quem é."""
    texto = (identificador or "").strip()
    if not texto:
        return "anonimo"
    return "u_" + hashlib.sha256(f"{tenant_id}:{texto}".encode("utf-8")).hexdigest()[:16]


# ---------------------------------------------------------------------------
# Privacidade do comentário livre
# ---------------------------------------------------------------------------

_PADROES_DADO_PESSOAL = [
    re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"),  # e-mail
    re.compile(r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b"),  # CNPJ
    re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"),  # CPF
    re.compile(r"(?:\+?55\s?)?\(?\b\d{2}\)?\s?9?\d{4}[-\s]?\d{4}\b"),  # telefone
    re.compile(r"\b\d{5}-\d{3}\b"),  # CEP
]


def remover_dados_pessoais(texto: str | None) -> str | None:
    """Troca CPF/CNPJ, e-mail, telefone e CEP por "[removido]" e limita o
    tamanho. Nomes próprios não são detectáveis com segurança — a interface
    orienta a não escrever dados de cliente no comentário."""
    if texto is None:
        return None
    limpo = str(texto).strip()
    for padrao in _PADROES_DADO_PESSOAL:
        limpo = padrao.sub("[removido]", limpo)
    limpo = limpo[:TAMANHO_MAXIMO_COMENTARIO]
    return limpo or None


# ---------------------------------------------------------------------------
# Montagem e validação dos registros
# ---------------------------------------------------------------------------


def _normalizar(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", str(texto).strip().lower()).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", "_", texto).strip("_")


def _normalizar_motivos(motivos, sku: str) -> list[str]:
    if motivos is None:
        return []
    if isinstance(motivos, str):
        motivos = [motivos]
    resultado = []
    for motivo in motivos:
        m = _normalizar(motivo)
        if m == "demanda_diferente":
            m = "demanda_diferente_da_prevista"
        if m not in MOTIVOS:
            raise DecisaoInvalida(f"{sku}: motivo desconhecido {motivo!r} (use um de: {', '.join(MOTIVOS)}).")
        if m not in resultado:
            resultado.append(m)
    return resultado


def _contexto(sku_payload: dict) -> dict:
    return {campo: sku_payload.get(campo) for campo in CAMPOS_CONTEXTO if campo in sku_payload}


def montar_registros(
    payload: dict,
    itens: list[dict],
    usuario: str | None = None,
    tenant_id: str | None = None,
) -> list[dict]:
    """Converte as decisões do comprador (`itens`) em registros prontos para
    gravar, usando o payload da análise (o mesmo que a interface recebeu)
    como fonte do snapshot. Um item com `"sku": "*"` aplica a decisão a
    todos os SKUs com compra sugerida que não tenham item próprio — é o
    "aceitar tudo" em um clique, com ajustes por exceção."""
    tenant_id = tenant_id or tenant_atual()
    analise_id = payload.get("analise_id")
    if not analise_id:
        raise DecisaoInvalida("a análise não tem identificador (analise_id); gere a análise novamente.")
    skus = {s["sku"]: s for s in payload.get("skus", [])}
    decidido_por = pseudonimizar_usuario(usuario, tenant_id)

    explicitos = {item.get("sku") for item in itens if item.get("sku") != "*"}
    expandidos: list[dict] = []
    for item in itens:
        if item.get("sku") == "*":
            for sku, dados in skus.items():
                if sku not in explicitos and (dados.get("quantidade_sugerida") or 0) > 0:
                    expandidos.append({**item, "sku": sku})
        else:
            expandidos.append(item)

    registros = []
    vistos: set[str] = set()
    for item in expandidos:
        sku = item.get("sku")
        if sku not in skus:
            raise DecisaoInvalida(f"SKU {sku!r} não está nesta análise.")
        if sku in vistos:
            raise DecisaoInvalida(f"{sku}: mais de uma decisão para o mesmo SKU.")
        vistos.add(sku)
        dados = skus[sku]
        decisao = _normalizar(item.get("decisao", ""))
        if decisao not in DECISOES:
            raise DecisaoInvalida(f"{sku}: decisão {item.get('decisao')!r} inválida (use {', '.join(DECISOES)}).")
        sugerida = int(dados.get("quantidade_sugerida") or 0)
        fornecedor_sugerido = dados.get("fornecedor_recomendado")
        motivos = _normalizar_motivos(item.get("motivos"), sku)
        quantidade = item.get("quantidade_final")
        fornecedor = (item.get("fornecedor_final") or "").strip() or None

        if quantidade is not None:
            try:
                quantidade = int(quantidade)
            except (TypeError, ValueError) as exc:
                raise DecisaoInvalida(f"{sku}: quantidade final inválida {item.get('quantidade_final')!r}.") from exc
            if quantidade < 0:
                raise DecisaoInvalida(f"{sku}: quantidade final não pode ser negativa.")

        if decisao == "aceitou":
            if quantidade not in (None, sugerida) or fornecedor not in (None, fornecedor_sugerido):
                raise DecisaoInvalida(f"{sku}: quantidade/fornecedor diferentes da sugestão — use 'ajustou'.")
            quantidade, fornecedor = sugerida, fornecedor_sugerido
        elif decisao == "ajustou":
            quantidade = sugerida if quantidade is None else quantidade
            fornecedor = fornecedor or fornecedor_sugerido
            if quantidade == sugerida and fornecedor == fornecedor_sugerido:
                raise DecisaoInvalida(f"{sku}: 'ajustou' sem mudar quantidade nem fornecedor — use 'aceitou'.")
        else:  # recusou / adiou: nada comprado agora
            quantidade, fornecedor = 0, None
        if decisao in DECISOES_QUE_EXIGEM_MOTIVO and not motivos:
            raise DecisaoInvalida(f"{sku}: informe pelo menos um motivo para '{decisao}'.")

        registros.append(
            {
                "tenant_id": tenant_id,
                "analise_id": str(analise_id),
                "data_referencia": payload.get("data_referencia"),
                "versao_alfred": versao_alfred(),
                "versao_metodo_previsao": payload.get("versao_metodo_previsao"),
                "sku": sku,
                "categoria": dados.get("categoria"),
                "canal": item.get("canal"),
                "deposito": dados.get("deposito"),
                "contexto": _contexto(dados),
                "quantidade_sugerida": sugerida,
                "fornecedor_sugerido": fornecedor_sugerido,
                "urgencia": dados.get("urgencia"),
                "decisao": decisao,
                "quantidade_final": int(quantidade),
                "fornecedor_final": fornecedor,
                "motivos": motivos,
                "comentario": remover_dados_pessoais(item.get("comentario")),
                "decidido_por": decidido_por,
            }
        )
    return registros


def validar_registros_pendentes(registros: list[dict]) -> list[dict]:
    """Revalida registros que voltaram da fila do navegador antes de
    regravar (não confia no cliente): só os campos conhecidos, enums
    válidos, comentário filtrado, tenant do servidor."""
    campos = {
        "analise_id", "data_referencia", "versao_alfred", "versao_metodo_previsao", "sku", "categoria", "canal",
        "deposito", "contexto", "quantidade_sugerida", "fornecedor_sugerido", "urgencia", "decisao",
        "quantidade_final", "fornecedor_final", "motivos", "comentario", "decidido_por",
    }
    validos = []
    for registro in registros:
        sku = str(registro.get("sku", "?"))
        if registro.get("decisao") not in DECISOES:
            raise DecisaoInvalida(f"{sku}: decisão inválida no registro pendente.")
        limpo = {k: v for k, v in registro.items() if k in campos}
        limpo["motivos"] = _normalizar_motivos(registro.get("motivos"), sku)
        limpo["comentario"] = remover_dados_pessoais(registro.get("comentario"))
        limpo["contexto"] = {k: v for k, v in (registro.get("contexto") or {}).items() if k in CAMPOS_CONTEXTO}
        if int(limpo.get("quantidade_final", -1)) < 0 or not limpo.get("analise_id"):
            raise DecisaoInvalida(f"{sku}: registro pendente incompleto.")
        limpo["tenant_id"] = tenant_atual()
        validos.append(limpo)
    return validos


# ---------------------------------------------------------------------------
# Persistência tolerante a falha
# ---------------------------------------------------------------------------


def _obter_client():
    """Cliente Supabase com timeout curto (banco pausado não pode travar a
    resposta). None quando não configurado."""
    url = os.environ.get("SUPABASE_URL")
    chave = os.environ.get("SUPABASE_SERVICE_ROLE_KEY")
    if not url or not chave:
        return None
    from supabase import ClientOptions, create_client  # import tardio: opcional

    return create_client(url, chave, options=ClientOptions(postgrest_client_timeout=TIMEOUT_BANCO_SEGUNDOS))


def registrar(registros: list[dict], client=None) -> ResultadoRegistro:
    """Grava (upsert idempotente) os registros. Nunca levanta exceção por
    causa do banco: se não estiver configurado, pausado ou fora do ar,
    devolve tudo em `pendentes` com um aviso para o usuário."""
    if not registros:
        return ResultadoRegistro(registrados=0)
    try:
        client = client or _obter_client()
    except Exception as exc:  # noqa: BLE001 — qualquer falha de conexão vira pendência, nunca erro
        client, erro = None, exc
    else:
        erro = None
    if client is None:
        motivo = f" ({type(erro).__name__})" if erro else " (SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY não configuradas)"
        return ResultadoRegistro(
            registrados=0,
            pendentes=registros,
            aviso=f"Banco de decisões indisponível{motivo}: {len(registros)} decisão(ões) guardada(s) "
            "neste navegador para envio automático assim que o banco voltar. Nada foi perdido.",
        )
    try:
        client.table("decisoes_compra").upsert(registros, on_conflict="tenant_id,analise_id,sku").execute()
    except Exception as exc:  # noqa: BLE001
        return ResultadoRegistro(
            registrados=0,
            pendentes=registros,
            aviso=f"Não consegui gravar as decisões agora ({type(exc).__name__}: o banco pode estar pausado "
            f"ou fora do ar). {len(registros)} decisão(ões) guardada(s) neste navegador para reenvio "
            "automático. Nada foi perdido.",
        )
    return ResultadoRegistro(registrados=len(registros))


# ---------------------------------------------------------------------------
# Leitura (fechamento do ciclo, painel, exportação)
# ---------------------------------------------------------------------------


class DecisoesIndisponivel(Exception):
    """Banco de decisões não configurado ou fora do ar (leitura). Escritas
    nunca levantam isto — ver `registrar`."""


TAMANHO_PAGINA_LEITURA = 1000


def _ler_tabela(client, tabela: str, tenant_id: str) -> list[dict]:
    linhas: list[dict] = []
    inicio = 0
    while True:
        resposta = (
            client.table(tabela)
            .select("*")
            .eq("tenant_id", tenant_id)
            .range(inicio, inicio + TAMANHO_PAGINA_LEITURA - 1)
            .execute()
        )
        lote = resposta.data or []
        linhas.extend(lote)
        if len(lote) < TAMANHO_PAGINA_LEITURA:
            return linhas
        inicio += TAMANHO_PAGINA_LEITURA


def buscar_decisoes_e_resultados(client=None, tenant_id: str | None = None):
    """(decisões, resultados) do tenant como DataFrames. Levanta
    `DecisoesIndisponivel` se o banco não estiver acessível."""
    import pandas as pd

    tenant_id = tenant_id or tenant_atual()
    try:
        client = client or _obter_client()
        if client is None:
            raise DecisoesIndisponivel(
                "Banco de decisões não configurado (SUPABASE_URL/SUPABASE_SERVICE_ROLE_KEY)."
            )
        decisoes_df = pd.DataFrame(_ler_tabela(client, "decisoes_compra", tenant_id))
        resultados_df = pd.DataFrame(_ler_tabela(client, "resultados_decisao", tenant_id))
    except DecisoesIndisponivel:
        raise
    except Exception as exc:  # noqa: BLE001
        raise DecisoesIndisponivel(
            f"Não consegui ler o banco de decisões agora ({type(exc).__name__}: pode estar pausado ou fora do ar)."
        ) from exc
    return decisoes_df, resultados_df


def gravar_resultados(resultados: list[dict], client=None) -> int:
    """Upsert dos resultados (chave: decisao_id). Levanta
    `DecisoesIndisponivel` se o banco estiver fora — o fechamento pode ser
    refeito depois com as mesmas planilhas, nada se perde."""
    if not resultados:
        return 0
    try:
        client = client or _obter_client()
        if client is None:
            raise DecisoesIndisponivel("Banco de decisões não configurado.")
        client.table("resultados_decisao").upsert(resultados, on_conflict="decisao_id").execute()
    except DecisoesIndisponivel:
        raise
    except Exception as exc:  # noqa: BLE001
        raise DecisoesIndisponivel(
            f"Não consegui gravar os resultados ({type(exc).__name__}). Nada foi alterado; tente de novo "
            "com as mesmas planilhas quando o banco voltar."
        ) from exc
    return len(resultados)


# ---------------------------------------------------------------------------
# Fechamento do ciclo: sugestão × decisão × realidade
# ---------------------------------------------------------------------------

# "Sobrou" = estoque no fim do período acima de 60 dias do giro realizado
# (mesmo limiar de excesso de analysis.py).
LIMIAR_SOBRA_DIAS = 60


def calcular_resultados(decisoes_df, vendas, estoque, periodo_fim) -> list[dict]:
    """Resultado real de cada decisão, do dia da análise (`data_referencia`)
    até `periodo_fim` (exclusive), a partir das planilhas NOVAS do período:
    - vendido: unidades vendidas do SKU no período;
    - dias_ruptura: dias com `em_ruptura` no período (se a coluna existir);
    - estoque_final: `estoque_atual` do SKU na planilha de estoque nova;
    - previsto_no_periodo: previsão diária média da sugestão × dias;
    - erro_previsao_relativo: (previsto − vendido) ÷ vendido;
    - resultado: "rompeu" (teve ruptura, ou terminou zerado tendo vendido),
      "sobrou" (terminou com mais de 60 dias do giro realizado, ou com
      estoque sem vender nada), "vendeu" (nem um nem outro) ou "sem_dado"
      (SKU fora da planilha de estoque nova e sem marcação de ruptura)."""
    import pandas as pd

    periodo_fim = pd.Timestamp(periodo_fim).normalize()
    estoque_por_sku = dict(zip(estoque["sku"], estoque["estoque_atual"])) if estoque is not None else {}
    vendas = vendas.assign(_dia=vendas["data"].dt.normalize())
    tem_ruptura = "em_ruptura" in vendas.columns
    resultados = []
    for d in decisoes_df.to_dict("records"):
        inicio = pd.Timestamp(d["data_referencia"]).normalize()
        dias = int((periodo_fim - inicio).days)
        if dias <= 0:
            continue
        do_sku = vendas.loc[(vendas["sku"] == d["sku"]) & (vendas["_dia"] >= inicio) & (vendas["_dia"] < periodo_fim)]
        vendido = float(do_sku["quantidade"].sum())
        dias_ruptura = int(do_sku.loc[do_sku["em_ruptura"].fillna(False).astype(bool), "_dia"].nunique()) if tem_ruptura else 0
        estoque_final = estoque_por_sku.get(d["sku"])
        estoque_final = None if estoque_final is None or pd.isna(estoque_final) else float(estoque_final)

        contexto = d.get("contexto") or {}
        previsto = None
        if contexto.get("previsao_periodo") is not None and contexto.get("previsao_periodo_dias"):
            previsto = float(contexto["previsao_periodo"]) / float(contexto["previsao_periodo_dias"]) * dias
        elif contexto.get("velocidade_referencia") is not None:
            previsto = float(contexto["velocidade_referencia"]) * dias
        erro = (previsto - vendido) / vendido if previsto is not None and vendido > 0 else None

        if dias_ruptura > 0 or (estoque_final == 0 and vendido > 0):
            resultado = "rompeu"
        elif estoque_final is None:
            resultado = "sem_dado"
        elif (vendido == 0 and estoque_final > 0) or (vendido > 0 and estoque_final > LIMIAR_SOBRA_DIAS * vendido / dias):
            resultado = "sobrou"
        else:
            resultado = "vendeu"

        resultados.append(
            {
                "decisao_id": d["id"],
                "tenant_id": d.get("tenant_id") or tenant_atual(),
                "periodo_inicio": inicio.date().isoformat(),
                "periodo_fim": periodo_fim.date().isoformat(),
                "dias": dias,
                "vendido": vendido,
                "dias_ruptura": dias_ruptura,
                "estoque_final": estoque_final,
                "previsto_no_periodo": previsto,
                "erro_previsao_relativo": erro,
                "resultado": resultado,
            }
        )
    return resultados


# ---------------------------------------------------------------------------
# Painel de aprendizado
# ---------------------------------------------------------------------------

MINIMO_DECISOES_PARA_SUGESTAO = 5
LIMIAR_TAXA_CORRECAO_ALTA = 0.40


def _taxa(n: int, total: int) -> float | None:
    return round(n / total, 4) if total else None


def painel_aprendizado(decisoes_df, resultados_df=None) -> dict:
    """Onde o comprador mais corrige o Alfred, com o erro de previsão nesses
    casos, e sugestões (regras fixas, com os números) de onde melhorar o
    modelo. Corrigir = ajustar ou recusar; adiar não conta como correção
    (é decisão de momento, não discordância com o número)."""
    import pandas as pd

    if decisoes_df is None or decisoes_df.empty:
        return {"total_decisoes": 0, "por_decisao": {}, "por_categoria": [], "por_motivo": [],
                "por_confianca": [], "resultados": {}, "sugestoes": []}

    df = decisoes_df.copy()
    df["categoria"] = df["categoria"].fillna("(sem categoria)")
    df["corrigiu"] = df["decisao"].isin(["ajustou", "recusou"])
    df["confianca"] = df["contexto"].map(lambda c: (c or {}).get("confianca_previsao") or "desconhecida")
    df["razao_quantidade"] = df.apply(
        lambda r: r["quantidade_final"] / r["quantidade_sugerida"]
        if r["decisao"] == "ajustou" and r["quantidade_sugerida"] else None,
        axis=1,
    )
    if resultados_df is not None and not resultados_df.empty:
        df = df.merge(resultados_df[["decisao_id", "vendido", "previsto_no_periodo", "resultado"]],
                      left_on="id", right_on="decisao_id", how="left")
    else:
        df["vendido"] = df["previsto_no_periodo"] = df["resultado"] = None

    def _erro(sub):
        com = sub.dropna(subset=["vendido", "previsto_no_periodo"])
        vendido = com["vendido"].astype(float).sum()
        if com.empty or vendido <= 0:
            return None, None
        diferenca = com["previsto_no_periodo"].astype(float) - com["vendido"].astype(float)
        return round(float(diferenca.abs().sum() / vendido), 4), round(float(diferenca.sum() / vendido), 4)

    total = len(df)
    por_decisao = {d: int((df["decisao"] == d).sum()) for d in DECISOES}

    por_categoria = []
    for categoria, sub in df.groupby("categoria"):
        wape_corr, vies_corr = _erro(sub[sub["corrigiu"]])
        wape_acei, vies_acei = _erro(sub[sub["decisao"] == "aceitou"])
        razoes = sub["razao_quantidade"].dropna()
        motivos = pd.Series([m for ms in sub.loc[sub["corrigiu"], "motivos"] for m in (ms or [])])
        por_categoria.append({
            "categoria": categoria,
            "decisoes": int(len(sub)),
            "taxa_aceitacao": _taxa(int((sub["decisao"] == "aceitou").sum()), len(sub)),
            "taxa_correcao": _taxa(int(sub["corrigiu"].sum()), len(sub)),
            "quantidade_final_sobre_sugerida_media": round(float(razoes.mean()), 4) if len(razoes) else None,
            "motivo_mais_comum": motivos.mode().iloc[0] if len(motivos) else None,
            "wape_previsao_quando_corrigiu": wape_corr,
            "vies_previsao_quando_corrigiu": vies_corr,
            "wape_previsao_quando_aceitou": wape_acei,
            "vies_previsao_quando_aceitou": vies_acei,
        })
    por_categoria.sort(key=lambda c: (-(c["taxa_correcao"] or 0), -c["decisoes"]))

    corrigidas = df[df["corrigiu"]]
    contagem_motivos: dict[str, int] = {}
    categorias_motivo: dict[str, dict[str, int]] = {}
    for _, linha in df.iterrows():
        for m in linha["motivos"] or []:
            contagem_motivos[m] = contagem_motivos.get(m, 0) + 1
            categorias_motivo.setdefault(m, {}).setdefault(linha["categoria"], 0)
            categorias_motivo[m][linha["categoria"]] += 1
    por_motivo = [
        {"motivo": m, "rotulo": ROTULOS_MOTIVOS.get(m, m), "vezes": n,
         "participacao_nas_correcoes": _taxa(int(corrigidas["motivos"].map(lambda ms: m in (ms or [])).sum()), len(corrigidas)),
         "categoria_mais_citada": max(categorias_motivo[m], key=categorias_motivo[m].get)}
        for m, n in sorted(contagem_motivos.items(), key=lambda x: -x[1])
    ]

    por_confianca = []
    for conf, sub in df.groupby("confianca"):
        por_confianca.append({"confianca": conf, "decisoes": int(len(sub)),
                              "taxa_correcao": _taxa(int(sub["corrigiu"].sum()), len(sub))})

    resultados = {}
    if df["resultado"].notna().any():
        resultados = {r: int((df["resultado"] == r).sum()) for r in ("vendeu", "rompeu", "sobrou", "sem_dado")}
        resultados["por_decisao"] = {
            d: {r: int(((df["decisao"] == d) & (df["resultado"] == r)).sum()) for r in ("vendeu", "rompeu", "sobrou")}
            for d in DECISOES
        }

    return {
        "total_decisoes": total,
        "por_decisao": por_decisao,
        "taxa_aceitacao": _taxa(por_decisao["aceitou"], total),
        "taxa_correcao": _taxa(int(df["corrigiu"].sum()), total),
        "por_categoria": por_categoria,
        "por_motivo": por_motivo,
        "por_confianca": sorted(por_confianca, key=lambda c: c["confianca"]),
        "resultados": resultados,
        "sugestoes": _sugestoes(df, por_categoria),
    }


def _pct(valor: float | None) -> str:
    return "—" if valor is None else f"{valor * 100:.0f}%"


def _sugestoes(df, por_categoria: list[dict]) -> list[str]:
    """Regras fixas e auditáveis (nenhuma IA) que apontam onde melhorar."""
    sugestoes = []
    for c in por_categoria:
        if c["decisoes"] < MINIMO_DECISOES_PARA_SUGESTAO or (c["taxa_correcao"] or 0) < LIMIAR_TAXA_CORRECAO_ALTA:
            continue
        texto = (f"{c['categoria']}: o comprador corrige {_pct(c['taxa_correcao'])} das sugestões "
                 f"({c['decisoes']} decisões)")
        if c["motivo_mais_comum"] == "demanda_diferente_da_prevista":
            texto += ", principalmente por 'demanda diferente da prevista' — revisar a previsão desta categoria"
            if c["vies_previsao_quando_corrigiu"] is not None:
                direcao = "superestimou" if c["vies_previsao_quando_corrigiu"] > 0 else "subestimou"
                texto += (f" (nesses casos a previsão {direcao} em {_pct(abs(c['vies_previsao_quando_corrigiu']))}, "
                          f"WAPE {_pct(c['wape_previsao_quando_corrigiu'])})")
        elif c["motivo_mais_comum"] in ("prazo", "fornecedor"):
            texto += f", principalmente por '{ROTULOS_MOTIVOS[c['motivo_mais_comum']]}' — revisar cadastro de lead time/fornecedor"
        elif c["motivo_mais_comum"] == "preco":
            texto += ", principalmente por 'Preço' — revisar custo cadastrado e cotações"
        elif c["motivo_mais_comum"] == "orcamento":
            texto += ", principalmente por 'Orçamento' — considerar um teto de orçamento padrão para a categoria"
        elif c["motivo_mais_comum"]:
            texto += f", principalmente por '{ROTULOS_MOTIVOS.get(c['motivo_mais_comum'], c['motivo_mais_comum'])}'"
        razao = c["quantidade_final_sobre_sugerida_media"]
        if razao is not None and abs(razao - 1) >= 0.2:
            texto += (f". Nos ajustes, a compra final foi em média {_pct(razao)} da sugerida"
                      f" ({'o Alfred sugere demais' if razao < 1 else 'o Alfred sugere de menos'})")
        sugestoes.append(texto + ".")

    baixa = df[df["confianca"] == "baixa"]
    alta = df[df["confianca"] == "alta"]
    if len(baixa) >= MINIMO_DECISOES_PARA_SUGESTAO and len(alta):
        taxa_baixa, taxa_alta = baixa["corrigiu"].mean(), alta["corrigiu"].mean()
        if taxa_baixa >= taxa_alta + 0.2:
            sugestoes.append(
                f"Sugestões com previsão de confiança BAIXA são corrigidas {_pct(taxa_baixa)} das vezes "
                f"(contra {_pct(taxa_alta)} nas de confiança alta) — os avisos de confiança estão "
                "identificando bem onde a previsão falha; priorizar mais histórico/categoria para esses SKUs."
            )
    if df["resultado"].notna().any():
        aceitas = df[(df["decisao"] == "aceitou") & df["resultado"].notna()]
        if len(aceitas) >= MINIMO_DECISOES_PARA_SUGESTAO:
            rompeu = (aceitas["resultado"] == "rompeu").mean()
            sobrou = (aceitas["resultado"] == "sobrou").mean()
            if rompeu >= 0.2:
                sugestoes.append(f"{_pct(rompeu)} das sugestões ACEITAS terminaram em ruptura — o estoque de "
                                 "segurança ou a previsão estão baixos demais.")
            if sobrou >= 0.3:
                sugestoes.append(f"{_pct(sobrou)} das sugestões ACEITAS terminaram com sobra — a previsão ou o "
                                 "MOQ estão levando a compras grandes demais.")
    return sugestoes


# ---------------------------------------------------------------------------
# Exportação (preparação para avaliação e RAG — nada é treinado aqui)
# ---------------------------------------------------------------------------


def _texto_rag(d: dict, r: dict | None) -> str:
    c = d.get("contexto") or {}
    partes = [
        f"Em {d.get('data_referencia')}, o Alfred sugeriu comprar {d.get('quantidade_sugerida')} un. do SKU "
        f"{d.get('sku')} ({c.get('produto') or 'produto'}; categoria {d.get('categoria') or '—'}) com "
        f"{d.get('fornecedor_sugerido') or '—'}, urgência {d.get('urgencia') or '—'}.",
    ]
    if c.get("justificativa_previsao"):
        partes.append(f"Previsão: {c['justificativa_previsao']}.")
    motivos = ", ".join(ROTULOS_MOTIVOS.get(m, m) for m in (d.get("motivos") or [])) or "sem motivo informado"
    partes.append(f"O comprador {d.get('decisao')} (comprou {d.get('quantidade_final')} un.; motivo: {motivos}).")
    if r:
        partes.append(f"Resultado em {r.get('dias')} dias: vendeu {r.get('vendido'):.0f} un., "
                      f"{r.get('dias_ruptura')} dia(s) de ruptura, resultado '{r.get('resultado')}'.")
    return " ".join(partes)


def montar_dataset(decisoes_df, resultados_df=None) -> list[dict]:
    """Um registro por decisão: contexto, sugestão, decisão, resultado e um
    texto pronto para indexação em RAG. Sem `decidido_por` (não é útil para
    avaliação e é identificador de pessoa, mesmo pseudônimo)."""
    resultados = {}
    if resultados_df is not None and not resultados_df.empty:
        resultados = {r["decisao_id"]: r for r in resultados_df.to_dict("records")}
    linhas = []
    for d in decisoes_df.to_dict("records") if decisoes_df is not None else []:
        r = resultados.get(d.get("id"))
        linhas.append({
            "id": d.get("id"),
            "tenant_id": d.get("tenant_id"),
            "data_referencia": d.get("data_referencia"),
            "versao_alfred": d.get("versao_alfred"),
            "versao_metodo_previsao": d.get("versao_metodo_previsao"),
            "sku": d.get("sku"),
            "categoria": d.get("categoria"),
            "contexto": d.get("contexto"),
            "sugestao": {"quantidade": d.get("quantidade_sugerida"), "fornecedor": d.get("fornecedor_sugerido"),
                         "urgencia": d.get("urgencia")},
            "decisao": {"tipo": d.get("decisao"), "quantidade_final": d.get("quantidade_final"),
                        "fornecedor_final": d.get("fornecedor_final"), "motivos": d.get("motivos") or [],
                        "comentario": d.get("comentario")},
            "resultado": None if r is None else {k: r.get(k) for k in (
                "periodo_inicio", "periodo_fim", "dias", "vendido", "dias_ruptura", "estoque_final",
                "previsto_no_periodo", "erro_previsao_relativo", "resultado")},
            "texto_rag": _texto_rag(d, r),
        })
    return linhas


def exportar_jsonl(dataset: list[dict]) -> bytes:
    import json

    return "".join(json.dumps(linha, ensure_ascii=False, default=str) + "\n" for linha in dataset).encode("utf-8")


def exportar_csv(dataset: list[dict]) -> bytes:
    import pandas as pd

    plano = []
    for linha in dataset:
        resultado = linha["resultado"] or {}
        plano.append({
            "id": linha["id"], "data_referencia": linha["data_referencia"], "sku": linha["sku"],
            "categoria": linha["categoria"], "versao_metodo_previsao": linha["versao_metodo_previsao"],
            "quantidade_sugerida": linha["sugestao"]["quantidade"], "fornecedor_sugerido": linha["sugestao"]["fornecedor"],
            "urgencia": linha["sugestao"]["urgencia"], "decisao": linha["decisao"]["tipo"],
            "quantidade_final": linha["decisao"]["quantidade_final"], "fornecedor_final": linha["decisao"]["fornecedor_final"],
            "motivos": ";".join(linha["decisao"]["motivos"]), "confianca_previsao": (linha["contexto"] or {}).get("confianca_previsao"),
            "previsao_periodo": (linha["contexto"] or {}).get("previsao_periodo"),
            "vendido": resultado.get("vendido"), "dias_ruptura": resultado.get("dias_ruptura"),
            "resultado": resultado.get("resultado"), "erro_previsao_relativo": resultado.get("erro_previsao_relativo"),
            "texto_rag": linha["texto_rag"],
        })
    return pd.DataFrame(plano).to_csv(index=False).encode("utf-8-sig")
