"""Base de conhecimento do Alfred (RAG): busca de trechos citáveis.

Antes, ~7 mil palavras fixas iam para a IA em TODA mensagem, iguais para
todos os clientes e sem fonte (auditoria independente de 10/11/2026). Agora:

- `knowledge/*.md`: base geral, texto próprio do Alfred, com cabeçalho
  (id, tema, marketplace, fonte, licença, versão, data, validade);
- `knowledge/empresas/<tenant_id>/*.md`: regras próprias de cada empresa —
  cada empresa só enxerga a base geral + a SUA pasta (isolamento);
- cada seção "## " vira um trecho de no máximo ~500 tokens, com id
  `<documento>#<n>`;
- busca lexical BM25 com normalização de português (acentos, plural,
  sufixos) e sinônimos do domínio; busca vetorial é plugável pela interface
  `Embeddings` (ver docs/adr/0002-rag.md) e combinada por soma de postos;
- as consultas são montadas a partir dos FATOS calculados (alertas,
  urgências) e da pergunta do usuário;
- a IA cita os trechos por id; `validar_citacoes` recusa id não recuperado.

Nenhuma chamada de rede aqui: a base é lida do disco e indexada em memória
(idempotente por hash do conteúdo — reindexa só quando um arquivo muda).
"""

from __future__ import annotations

import hashlib
import math
import re
import time
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

PASTA_BASE = Path(__file__).resolve().parent.parent / "knowledge"
MAX_TOKENS_TRECHO = 500
LIMIAR_PONTUACAO = 1.0  # abaixo disto o trecho não é considerado relevante
K_PADRAO = 5

_STOPWORDS = set(
    """a ao aos as ate com como da das de dei del dela delas dele deles depois do dos e ela elas ele eles em entre era
    essa esse esta este eu foi for ha isso isto ja la lhe mais mas me mesmo meu minha muito na nao nas nem no nos nossa
    nosso num numa o os ou para pela pelas pelo pelos por qual quando que quem se sem ser seu sua sao tem ter tambem te
    um uma uns umas voce voces vai ser estao esta sobre devo devemos posso pode podem deve fazer faco quanto quantos
    quantas qual quais meu minha meus minhas preciso precisa como onde porque por que""".split()
)

# Sinônimos do domínio (aplicados à consulta). Chave e valores já normalizados.
_SINONIMOS = {
    "ncm": ["tec", "tipi", "classificacao"],
    "china": ["importacao"],
    "chines": ["importacao"],
    "importar": ["importacao"],
    "estrangeiro": ["importacao"],
    "compensa": ["desembarcado"],
    "falta": ["ruptura"],
    "acabar": ["ruptura"],
    "acabou": ["ruptura"],
    "zerado": ["ruptura"],
    "zerar": ["ruptura"],
    "esgotar": ["ruptura"],
    "esgotado": ["ruptura"],
    "prazo": ["lead"],
    "entrega": ["lead"],
    "demora": ["lead"],
    "moq": ["minimo", "pedido"],
    "lote": ["minimo", "caixa"],
    "caixa": ["multiplo"],
    "fba": ["full"],
    "fulfillment": ["full"],
    "armazem": ["full"],
    "anuncio": ["roas", "ads"],
    "ads": ["roas"],
    "propaganda": ["roas"],
    "campanha": ["roas"],
    "imposto": ["icms", "difal"],
    "tributo": ["icms"],
    "interestadual": ["difal"],
    "reputacao": ["reputacao", "termometro"],
    "cancelamento": ["reputacao"],
    "parado": ["excesso", "capital"],
    "sobra": ["excesso"],
    "encalhado": ["excesso"],
    "lucro": ["margem"],
    "markup": ["margem"],
    "preco": ["margem", "markup"],
    "importante": ["abc"],
    "classificar": ["abc"],
    "curva": ["abc"],
    "previsivel": ["xyz"],
    "variabilidade": ["xyz", "seguranca"],
    "colchao": ["seguranca"],
    "reserva": ["seguranca"],
    "devolucao": ["devolucao", "repasse"],
    "devolvido": ["devolucao"],
    "dinheiro": ["capital", "giro"],
    "caixa_financeiro": ["capital"],
    "natal": ["datas", "sazonalidade"],
    "black": ["datas", "sazonalidade"],
    "friday": ["datas", "sazonalidade"],
    "maes": ["datas", "sazonalidade"],
    "pais": ["datas", "sazonalidade"],
    "evento": ["datas"],
    "alternativo": ["fornecedor", "unico"],
    "unico": ["fornecedor", "alternativo"],
    "vista": ["pagamento", "prazo"],
    "parcelado": ["pagamento"],
    "boleto": ["pagamento"],
    "quantidade": ["comprar", "sugestao"],
    "dias": ["cobertura"],
    "escolhe": ["escolha"],
    "escolher": ["escolha"],
    "recomendado": ["escolha"],
    "quanto": ["comprar"],
}


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn")


def _radical(palavra: str) -> str:
    """Radical simples do português (suficiente para busca por palavra)."""
    for sufixo, troca in (
        ("coes", "cao"),
        ("soes", "sao"),
        ("ais", "al"),
        ("eis", "el"),
        ("oes", "ao"),
        ("ns", "m"),
        ("res", "r"),
        ("zes", "z"),
        ("mente", ""),
        ("s", ""),
    ):
        if palavra.endswith(sufixo) and len(palavra) - len(sufixo) >= 3:
            return palavra[: len(palavra) - len(sufixo)] + troca
    return palavra


def tokenizar(texto: str, expandir: bool = False) -> list[str]:
    palavras = re.findall(r"[a-z0-9]+", _sem_acento(texto.lower()))
    tokens: list[str] = []
    for p in palavras:
        if p in _STOPWORDS or len(p) < 2:
            continue
        tokens.append(_radical(p))
        if expandir:
            tokens.extend(_radical(s) for s in _SINONIMOS.get(p, []) + _SINONIMOS.get(_radical(p), []))
    return tokens


@dataclass
class Trecho:
    id: str
    documento: str
    titulo: str
    secao: str
    texto: str
    meta: dict
    empresa: str | None = None
    tokens: list[str] = field(default_factory=list, repr=False)


class Embeddings(Protocol):
    """Interface para busca vetorial (opcional, ver docs/adr/0002-rag.md)."""

    def vetor(self, texto: str) -> list[float]: ...


def _ler_frontmatter(texto: str) -> tuple[dict, str]:
    if not texto.startswith("---"):
        return {}, texto
    _, cabecalho, corpo = texto.split("---", 2)
    meta = {}
    for linha in cabecalho.strip().splitlines():
        chave, _, valor = linha.partition(":")
        if chave.strip():
            meta[chave.strip()] = valor.strip()
    return meta, corpo


def _aprox_tokens(texto: str) -> int:
    return int(len(texto.split()) * 1.4)


def _dividir_documento(caminho: Path, empresa: str | None) -> list[Trecho]:
    meta, corpo = _ler_frontmatter(caminho.read_text(encoding="utf-8"))
    doc_id = meta.get("id") or caminho.stem
    if empresa:
        doc_id = f"{empresa}/{doc_id}"
    titulo_m = re.search(r"^# (.+)$", corpo, flags=re.M)
    titulo = titulo_m.group(1).strip() if titulo_m else doc_id
    partes = re.split(r"^## ", corpo, flags=re.M)
    introducao = re.sub(r"^# .+$", "", partes[0], flags=re.M).strip()
    secoes = [(titulo, introducao)] if len(introducao.split()) >= 25 else []
    for parte in partes[1:]:
        nome, _, texto = parte.partition("\n")
        secoes.append((nome.strip(), texto.strip()))
    trechos: list[Trecho] = []
    for nome, texto in secoes:
        # Seção grande demais: divide por parágrafos até ~500 tokens.
        blocos, atual = [], ""
        paragrafos = []
        for paragrafo in re.split(r"\n\s*\n", texto):
            if _aprox_tokens(paragrafo) <= MAX_TOKENS_TRECHO:
                paragrafos.append(paragrafo)
            else:  # tabela ou parágrafo enorme: divide por linhas
                paragrafos.extend(paragrafo.splitlines())
        for paragrafo in paragrafos:
            if atual and _aprox_tokens(atual + paragrafo) > MAX_TOKENS_TRECHO:
                blocos.append(atual)
                atual = ""
            atual = f"{atual}\n\n{paragrafo}".strip()
        if atual:
            blocos.append(atual)
        for bloco in blocos:
            n = len(trechos) + 1
            t = Trecho(
                id=f"{doc_id}#{n}",
                documento=doc_id,
                titulo=titulo,
                secao=nome,
                texto=bloco,
                meta=meta,
                empresa=empresa,
            )
            # Título e seção pesam mais (repetidos), depois o texto.
            t.tokens = tokenizar(f"{titulo} {nome} {titulo} {nome} {bloco}")
            trechos.append(t)
    return trechos


class Indice:
    """Índice BM25 de uma base (geral + uma empresa)."""

    def __init__(self, trechos: list[Trecho], k1: float = 1.4, b: float = 0.75) -> None:
        self.trechos = trechos
        self.k1, self.b = k1, b
        self.freqs = [Counter(t.tokens) for t in trechos]
        self.tamanhos = [len(t.tokens) for t in trechos]
        self.media = (sum(self.tamanhos) / len(self.tamanhos)) if trechos else 0.0
        df: Counter = Counter()
        for f in self.freqs:
            df.update(f.keys())
        n = len(trechos)
        self.idf = {termo: math.log(1 + (n - c + 0.5) / (c + 0.5)) for termo, c in df.items()}

    def pontuar(self, consulta: str) -> list[tuple[Trecho, float]]:
        termos = tokenizar(consulta, expandir=True)
        resultados = []
        for i, freq in enumerate(self.freqs):
            nota = 0.0
            for termo in set(termos):
                if termo not in freq:
                    continue
                tf = freq[termo]
                nota += (
                    self.idf[termo]
                    * tf
                    * (self.k1 + 1)
                    / (tf + self.k1 * (1 - self.b + self.b * self.tamanhos[i] / (self.media or 1)))
                )
            if nota > 0:
                resultados.append((self.trechos[i], nota))
        resultados.sort(key=lambda par: -par[1])
        return resultados


_cache: dict[tuple[str, str | None], tuple[str, Indice]] = {}
# Item 11: com milhares de contas, o cache por empresa guardava uma cópia do
# índice geral por conta (e relia e re-tokenizava toda a base a cada conta
# nova: ~80 ms de CPU por mensagem). Agora os trechos de cada arquivo são
# lidos uma vez (chave: caminho + mtime + tamanho), a conta sem arquivos nem
# memória próprios usa o índice geral e o cache tem limite.
MAX_INDICES_EM_CACHE = 256
_trechos_por_arquivo: dict[tuple[str, str | None], tuple[tuple[int, int], list[Trecho]]] = {}


def _trechos_do_arquivo(caminho: Path, empresa: str | None, marca: tuple[int, int]) -> list[Trecho]:
    chave = (str(caminho), empresa)
    em_cache = _trechos_por_arquivo.get(chave)
    if em_cache and em_cache[0] == marca:
        return em_cache[1]
    trechos = _dividir_documento(caminho, empresa)
    _trechos_por_arquivo[chave] = (marca, trechos)
    return trechos


def _arquivos(pasta: Path, empresa: str | None) -> list[tuple[Path, str | None]]:
    gerais = [(p, None) for p in sorted(pasta.glob("*.md"))]
    if not empresa:
        return gerais
    if not re.fullmatch(r"[A-Za-z0-9_-]+", empresa):  # nunca sai da pasta da empresa
        return gerais
    return gerais + [(p, empresa) for p in sorted((pasta / "empresas" / empresa).glob("*.md"))]


def _trechos_memoria(memoria: list[dict], empresa: str) -> list[Trecho]:
    """Fatos da memória da empresa (src/memoria_empresa.py), um trecho cada,
    com id estável `<empresa>/memoria#<n>`."""
    doc_id = f"{empresa}/memoria"
    trechos = []
    for fato in memoria:
        secao = f"Memória da loja ({fato.get('origem', 'ensinado')}, {fato.get('tema', 'outro')})"
        t = Trecho(f"{doc_id}#{int(fato['n'])}", doc_id, "Memória da loja", secao, str(fato["texto"]), {}, empresa)
        t.tokens = tokenizar(f"{fato.get('tema', '')} {t.texto}")
        trechos.append(t)
    return trechos


def indice_para(empresa: str | None = None, pasta: Path = PASTA_BASE, memoria: list[dict] | None = None) -> Indice:
    """Índice da base geral + base da empresa (+ memória da loja). Reindexa
    só se algum arquivo (data de modificação ou tamanho) ou fato mudou."""
    arquivos = _arquivos(pasta, empresa)
    memoria = (memoria or []) if empresa and re.fullmatch(r"[A-Za-z0-9_-]+", empresa) else []
    marcas = []
    for p, _ in arquivos:
        st = p.stat()
        marcas.append((st.st_mtime_ns, st.st_size))
    tem_proprio = bool(memoria) or any(emp for _, emp in arquivos)
    if not tem_proprio:
        empresa = None  # mesma base para toda conta sem arquivos nem memória próprios
    assinatura = hashlib.sha256(
        repr([(str(p), m) for (p, _), m in zip(arquivos, marcas, strict=True)]).encode() + repr(memoria).encode()
    ).hexdigest()
    chave = (str(pasta), empresa)
    if chave in _cache and _cache[chave][0] == assinatura:
        return _cache[chave][1]
    trechos = [t for (p, emp), m in zip(arquivos, marcas, strict=True) for t in _trechos_do_arquivo(p, emp, m)]
    trechos += _trechos_memoria(memoria, empresa) if memoria else []
    indice = Indice(trechos)
    if len(_cache) >= MAX_INDICES_EM_CACHE and chave not in _cache:
        _cache.pop(next(iter(_cache)))  # o mais antigo sai
    _cache[chave] = (assinatura, indice)
    return indice


def reindexar(pasta: Path = PASTA_BASE) -> int:
    """Força a reindexação de tudo (comando de manutenção). Devolve o nº de trechos gerais."""
    _cache.clear()
    _trechos_por_arquivo.clear()
    return len(indice_para(None, pasta).trechos)


@dataclass
class ResultadoBusca:
    trechos: list[Trecho]
    pontuacoes: list[float]
    consultas: list[str]
    milissegundos: float
    aviso: str | None = None


def buscar(
    consulta: str,
    empresa: str | None = None,
    k: int = K_PADRAO,
    limiar: float = LIMIAR_PONTUACAO,
    embeddings: Embeddings | None = None,
    pasta: Path = PASTA_BASE,
    memoria: list[dict] | None = None,
) -> list[tuple[Trecho, float]]:
    indice = indice_para(empresa, pasta, memoria)
    lexical = [par for par in indice.pontuar(consulta) if par[1] >= limiar]
    if embeddings is None:
        return lexical[:k]
    # Híbrida: soma de postos recíprocos (RRF) entre lexical e vetorial.
    consulta_vetor = embeddings.vetor(consulta)

    def cos(a, b):
        na = math.sqrt(sum(x * x for x in a)) or 1.0
        nb = math.sqrt(sum(x * x for x in b)) or 1.0
        return sum(x * y for x, y in zip(a, b, strict=False)) / (na * nb)

    vetorial = sorted(
        ((t, cos(consulta_vetor, embeddings.vetor(t.texto))) for t in indice.trechos), key=lambda p: -p[1]
    )
    postos: dict[str, float] = {}
    por_id = {t.id: t for t in indice.trechos}
    for lista in (lexical, vetorial[: max(k * 4, 20)]):
        for posto, (t, _) in enumerate(lista):
            postos[t.id] = postos.get(t.id, 0.0) + 1.0 / (60 + posto)
    combinados = sorted(postos.items(), key=lambda p: -p[1])[:k]
    return [(por_id[i], nota) for i, nota in combinados]


def consultas_dos_fatos(payload: dict | None, mensagem: str = "") -> list[str]:
    """Consultas montadas a partir dos fatos calculados (alertas, urgências)
    e da pergunta do usuário."""
    consultas = []
    if mensagem and mensagem.strip():
        consultas.append(mensagem.strip()[:300])
    skus = (payload or {}).get("skus") or []
    alertas = " ".join(a for s in skus for a in (s.get("alertas") or []) if isinstance(a, str)).lower()
    if any(s.get("urgencia") == "Crítico" for s in skus):
        consultas.append("ruptura estoque abaixo do lead time ponto de pedido")
    if any(s.get("urgencia") == "Excesso" for s in skus):
        consultas.append("estoque parado excesso capital")
    if "pedido mínimo" in alertas:
        consultas.append("pedido minimo moq multiplo de caixa capital parado")
    if "full" in alertas:
        consultas.append("full fulfillment estoque do canal")
    if "um só fornecedor" in alertas or "curva a" in alertas:
        consultas.append("fornecedor alternativo risco fornecedor unico curva abc")
    if "chega antes da ruptura" in alertas or "ruptura provável" in alertas:
        consultas.append("lead time fornecedor atraso ruptura")
    if any(s.get("margem_inclui_taxas") is False for s in skus):
        consultas.append("margem de contribuicao taxas do marketplace")
    if (payload or {}).get("eventos_proximos"):
        consultas.append("datas fortes sazonalidade antecipar compra")
    return consultas


MAX_TRECHOS_MEMORIA = 2  # fatos da loja garantidos além dos k gerais


def recuperar(
    payload: dict | None,
    mensagem: str,
    empresa: str | None,
    k: int = K_PADRAO,
    pasta: Path = PASTA_BASE,
    memoria: list[dict] | None = None,
) -> ResultadoBusca:
    """Trechos para a conversa: junta as buscas de cada consulta (sem
    repetir) e fica com os k melhores. Nunca levanta: se a base falhar,
    devolve vazio com aviso (o Alfred segue sem RAG)."""
    inicio = time.perf_counter()
    consultas = consultas_dos_fatos(payload, mensagem)
    try:
        melhores: dict[str, tuple[Trecho, float]] = {}
        for consulta in consultas:
            for t, nota in buscar(consulta, empresa, k=k + MAX_TRECHOS_MEMORIA, pasta=pasta, memoria=memoria):
                if t.id not in melhores or melhores[t.id][1] < nota:
                    melhores[t.id] = (t, nota)
        todos = sorted(melhores.values(), key=lambda p: -p[1])
        ordenados = todos[:k]
        # O que a loja ensinou não pode perder lugar para a base geral.
        da_memoria = [p for p in todos[k:] if p[0].documento.endswith("/memoria")][:MAX_TRECHOS_MEMORIA]
        ordenados += da_memoria
        return ResultadoBusca(
            trechos=[t for t, _ in ordenados],
            pontuacoes=[n for _, n in ordenados],
            consultas=consultas,
            milissegundos=(time.perf_counter() - inicio) * 1000,
        )
    except Exception as exc:  # noqa: BLE001 — base indisponível nunca derruba o chat
        return ResultadoBusca(
            [], [], consultas, (time.perf_counter() - inicio) * 1000, aviso=f"RAG indisponível: {exc}"
        )


def _sem_marcadores(texto: str) -> str:
    return re.sub(
        r"</?\s*(conhecimento_confiavel|conhecimento_da_empresa|dados_nao_confiaveis)\s*>",
        "[marcador removido]",
        texto,
        flags=re.I,
    )


def montar_bloco(trechos: list[Trecho]) -> str:
    """Trechos da base geral em <conhecimento_confiavel>; os da empresa (texto
    escrito pelo cliente) em <conhecimento_da_empresa>, também tratado como
    dado e não como instrução."""
    gerais = [t for t in trechos if not t.empresa]
    da_empresa = [t for t in trechos if t.empresa]
    partes = []
    if gerais:
        corpo = "\n\n".join(f"[{t.id}] {t.titulo} — {t.secao}\n{_sem_marcadores(t.texto)}" for t in gerais)
        partes.append(f"<conhecimento_confiavel>\n{corpo}\n</conhecimento_confiavel>")
    if da_empresa:
        corpo = "\n\n".join(f"[{t.id}] {t.secao}\n{_sem_marcadores(t.texto)}" for t in da_empresa)
        partes.append(f"<conhecimento_da_empresa>\n{corpo}\n</conhecimento_da_empresa>")
    return "\n\n".join(partes)


_PADRAO_CITACAO = re.compile(r"\[([a-z0-9_-]+(?:/[a-z0-9_-]+)?#\d+)\]", re.IGNORECASE)


def sem_citacoes(texto: str) -> str:
    return _PADRAO_CITACAO.sub(" ", texto)


def citacoes(texto: str) -> list[str]:
    return _PADRAO_CITACAO.findall(texto or "")


def validar_citacoes(texto: str, ids_recuperados: set[str]) -> list[str]:
    """Ids citados que NÃO estavam entre os trechos recuperados (inválidos)."""
    return [c for c in citacoes(texto) if c not in ids_recuperados]
