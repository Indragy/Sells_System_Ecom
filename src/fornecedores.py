"""Cadastro de fornecedores: contatos protegidos, histórico, scorecard,
alternativas e rascunho de cotação.

- Contatos (nome, e-mail, telefone) são dado pessoal (LGPD): ficam cifrados
  no cofre, amarrados à empresa; só a própria empresa lê.
- Histórico de compras/cotações registra preço, lead time prometido e real,
  entrega no prazo e qualidade — a base do scorecard.
- Scorecard (0–100) por preço, prazo, qualidade e confiabilidade, calculado
  aqui (nunca pela IA). Dimensão sem dado não é inventada: fica None e entra
  em `lacunas`.
- O Alfred só redige o rascunho de cotação; quem envia é o comprador.
"""

from __future__ import annotations

import statistics
import uuid
from datetime import date

import cofre
import dados_empresa

CHAVE = "fornecedores_cadastro"
MAX_FORNECEDORES = 300
MAX_HISTORICO = 200
PESOS = {"preco": 0.3, "prazo": 0.25, "qualidade": 0.25, "confiabilidade": 0.2}


class FornecedorInvalido(ValueError):
    pass


def _texto(valor, campo: str, maximo: int = 120, obrigatorio: bool = False) -> str:
    texto = str(valor or "").strip()
    if obrigatorio and not texto:
        raise FornecedorInvalido(f"Informe {campo}.")
    if len(texto) > maximo:
        raise FornecedorInvalido(f"{campo} longo demais (máx. {maximo} caracteres).")
    return texto


def _numero(valor, campo: str, obrigatorio: bool = False) -> float | None:
    if valor is None or valor == "":
        if obrigatorio:
            raise FornecedorInvalido(f"Informe {campo}.")
        return None
    try:
        numero = float(valor)
    except (TypeError, ValueError) as exc:
        raise FornecedorInvalido(f"{campo} precisa ser um número.") from exc
    if numero < 0 or numero != numero:
        raise FornecedorInvalido(f"{campo} não pode ser negativo.")
    return numero


def _todos(tenant_id: str) -> list[dict]:
    salvos = dados_empresa.ler(tenant_id, CHAVE)
    return salvos if isinstance(salvos, list) else []


def _gravar(tenant_id: str, lista: list[dict]) -> None:
    dados_empresa.gravar(tenant_id, CHAVE, lista)


def _contatos_limpos(contatos) -> list[dict]:
    if not isinstance(contatos, list) or len(contatos) > 10:
        raise FornecedorInvalido("Envie de 0 a 10 contatos.")
    return [
        {
            "nome": _texto(c.get("nome"), "nome do contato", 80),
            "email": _texto(c.get("email"), "e-mail", 120),
            "telefone": _texto(c.get("telefone"), "telefone", 40),
        }
        for c in contatos
        if isinstance(c, dict) and any(c.get(k) for k in ("nome", "email", "telefone"))
    ]


def _publico(tenant_id: str, f: dict) -> dict:
    contatos = (
        cofre.decifrar(tenant_id, f"contatos_{f['id']}", f["contatos_cifrados"]) if f.get("contatos_cifrados") else []
    )
    return {
        "id": f["id"],
        "nome": f["nome"],
        "produtos": f.get("produtos", []),
        "contatos": contatos,
        "historico": f.get("historico", []),
        "scorecard": scorecard(f),
    }


def salvar_fornecedor(tenant_id: str, dados: dict) -> dict:
    """Cria (sem id) ou atualiza (com id) um fornecedor da empresa."""
    if not isinstance(dados, dict):
        raise FornecedorInvalido("Envie os dados do fornecedor.")
    lista = _todos(tenant_id)
    existente = next((f for f in lista if f["id"] == dados.get("id")), None) if dados.get("id") else None
    if dados.get("id") and existente is None:
        raise FornecedorInvalido("Fornecedor não encontrado.")
    if existente is None and len(lista) >= MAX_FORNECEDORES:
        raise FornecedorInvalido(f"No máximo {MAX_FORNECEDORES} fornecedores.")
    f = existente or {"id": uuid.uuid4().hex, "historico": []}
    f["nome"] = _texto(dados.get("nome"), "o nome do fornecedor", obrigatorio=True)
    f["produtos"] = [_texto(p, "produto", 80) for p in (dados.get("produtos") or [])][:100]
    if "contatos" in dados:
        f["contatos_cifrados"] = cofre.cifrar(tenant_id, f"contatos_{f['id']}", _contatos_limpos(dados["contatos"]))
    if existente is None:
        lista.append(f)
    _gravar(tenant_id, lista)
    return _publico(tenant_id, f)


def listar(tenant_id: str) -> list[dict]:
    return [_publico(tenant_id, f) for f in _todos(tenant_id)]


def excluir(tenant_id: str, fornecedor_id: str) -> bool:
    lista = _todos(tenant_id)
    nova = [f for f in lista if f["id"] != fornecedor_id]
    _gravar(tenant_id, nova)
    return len(nova) != len(lista)


def registrar_ocorrencia(tenant_id: str, fornecedor_id: str, dados: dict) -> dict:
    """Uma compra ou cotação: preço, lead time prometido/real, qualidade."""
    lista = _todos(tenant_id)
    f = next((x for x in lista if x["id"] == fornecedor_id), None)
    if f is None:
        raise FornecedorInvalido("Fornecedor não encontrado.")
    prometido = _numero(dados.get("lead_time_prometido_dias"), "lead time prometido")
    real = _numero(dados.get("lead_time_real_dias"), "lead time real")
    ocorrencia = {
        "data": _texto(dados.get("data") or date.today().isoformat(), "data", 10),
        "produto": _texto(dados.get("produto"), "produto", 80),
        "preco_unitario": _numero(dados.get("preco_unitario"), "preço unitário", obrigatorio=True),
        "lead_time_prometido_dias": prometido,
        "lead_time_real_dias": real,
        "no_prazo": (real <= prometido) if real is not None and prometido is not None else dados.get("no_prazo"),
        "qualidade_ok": dados.get("qualidade_ok") if isinstance(dados.get("qualidade_ok"), bool) else None,
    }
    f["historico"] = (f.get("historico", []) + [ocorrencia])[-MAX_HISTORICO:]
    _gravar(tenant_id, lista)
    return _publico(tenant_id, f)


def scorecard(f: dict) -> dict:
    """Notas 0–100 por dimensão e nota geral (média ponderada só do que tem dado)."""
    hist = f.get("historico") or []
    lacunas: list[str] = []
    precos = [h["preco_unitario"] for h in hist if h.get("preco_unitario") is not None]
    if len(precos) >= 2:
        variacao = (precos[-1] - precos[0]) / precos[0] * 100 if precos[0] else 0.0
        nota_preco = max(0.0, min(100.0, 100 - max(variacao, 0) * 2))  # cada 1% de aumento tira 2 pontos
    else:
        variacao, nota_preco = None, None
        lacunas.append("preço: precisa de pelo menos 2 registros")
    reais = [h["lead_time_real_dias"] for h in hist if h.get("lead_time_real_dias") is not None]
    pares = [
        (h["lead_time_real_dias"], h["lead_time_prometido_dias"])
        for h in hist
        if h.get("lead_time_real_dias") is not None and h.get("lead_time_prometido_dias") is not None
    ]
    if pares:
        atraso_medio = statistics.mean(r - p for r, p in pares)
        nota_prazo = max(0.0, min(100.0, 100 - max(atraso_medio, 0) * 10))  # cada dia de atraso médio tira 10
    else:
        atraso_medio, nota_prazo = None, None
        lacunas.append("prazo: sem lead time prometido e real registrados")
    qualidade = [h["qualidade_ok"] for h in hist if isinstance(h.get("qualidade_ok"), bool)]
    nota_qualidade = 100.0 * sum(qualidade) / len(qualidade) if qualidade else None
    if not qualidade:
        lacunas.append("qualidade: sem registro")
    entregas = [h["no_prazo"] for h in hist if isinstance(h.get("no_prazo"), bool)]
    nota_confiab = 100.0 * sum(entregas) / len(entregas) if entregas else None
    if not entregas:
        lacunas.append("confiabilidade: sem entrega registrada")
    notas = {"preco": nota_preco, "prazo": nota_prazo, "qualidade": nota_qualidade, "confiabilidade": nota_confiab}
    com_dado = {k: v for k, v in notas.items() if v is not None}
    geral = sum(v * PESOS[k] for k, v in com_dado.items()) / sum(PESOS[k] for k in com_dado) if com_dado else None
    lead_medio = statistics.mean(reais) if reais else None
    return {
        "notas": {k: None if v is None else round(v, 1) for k, v in notas.items()},
        "geral": None if geral is None else round(geral, 1),
        "variacao_preco_percentual": None if variacao is None else round(variacao, 1),
        "atraso_medio_dias": None if atraso_medio is None else round(atraso_medio, 1),
        "lead_time_medio_dias": None if lead_medio is None else round(lead_medio, 1),
        "lead_time_desvio_dias": round(statistics.pstdev(reais), 1) if len(reais) >= 2 else None,
        "registros": len(hist),
        "lacunas": lacunas,
    }


def alternativas(tenant_id: str, fornecedor_id: str, produto: str | None = None) -> dict:
    """Outros fornecedores da empresa (do mesmo produto, se informado), por nota."""
    lista = _todos(tenant_id)
    atual = next((f for f in lista if f["id"] == fornecedor_id), None)
    if atual is None:
        raise FornecedorInvalido("Fornecedor não encontrado.")
    alvo = (produto or "").strip().lower()
    candidatos = [
        f
        for f in lista
        if f["id"] != fornecedor_id and (not alvo or any(alvo == p.lower() for p in f.get("produtos", [])))
    ]
    ranqueados = sorted(
        ({"id": f["id"], "nome": f["nome"], "scorecard": scorecard(f)} for f in candidatos),
        key=lambda x: -(x["scorecard"]["geral"] or 0),
    )
    alerta = None
    if not ranqueados:
        alerta = (
            f"{atual['nome']} é o único fornecedor cadastrado"
            + (f" para {produto}" if produto else "")
            + ": sem plano B. Cote ao menos 2 alternativas antes de depender dele."
        )
    return {"fornecedor": atual["nome"], "alternativas": ranqueados, "alerta_fornecedor_unico": alerta}


def rascunho_cotacao(tenant_id: str, fornecedor_id: str, dados: dict) -> dict:
    """Texto pronto para o COMPRADOR revisar e enviar. O Alfred não envia nada."""
    lista = _todos(tenant_id)
    f = next((x for x in lista if x["id"] == fornecedor_id), None)
    if f is None:
        raise FornecedorInvalido("Fornecedor não encontrado.")
    produto = _texto(dados.get("produto"), "o produto", obrigatorio=True)
    quantidade = _numero(dados.get("quantidade"), "a quantidade", obrigatorio=True)
    prazo = _numero(dados.get("prazo_desejado_dias"), "o prazo desejado")
    contatos = _publico(tenant_id, f)["contatos"]
    saudacao = f"Olá, {contatos[0]['nome']}" if contatos and contatos[0].get("nome") else "Olá"
    linhas = [
        f"{saudacao}, tudo bem?",
        "",
        f"Estamos cotando {quantidade:g} unidades de {produto} e gostaríamos da sua proposta com:",
        "- preço unitário por faixa de quantidade e pedido mínimo (MOQ);",
        "- frete e impostos (IPI, ICMS/ST) destacados;",
        "- prazo de entrega" + (f" (precisamos em até {prazo:g} dias)" if prazo else "") + " e prazo de pagamento;",
        "- validade da proposta.",
        "",
        "Obrigado!",
    ]
    return {
        "para": [c.get("email") for c in contatos if c.get("email")],
        "assunto": f"Cotação: {produto} ({quantidade:g} un.)",
        "texto": "\n".join(linhas),
        "aviso": "Rascunho para você revisar e enviar. O Alfred não envia mensagens a fornecedores.",
    }
