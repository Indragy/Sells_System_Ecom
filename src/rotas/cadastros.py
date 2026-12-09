"""Cadastros da empresa (Fase II): perfil de público, fornecedores com
contatos protegidos e credenciais de integração (cofre). Tudo por empresa
(tenant): uma empresa nunca lê o cadastro da outra. Nada aqui compra, envia
mensagem ou chama marketplace — só guarda, calcula e redige."""

from __future__ import annotations

from fastapi import APIRouter, Body, Header, HTTPException

import cofre
import fornecedores
import memoria_empresa
import perfis
from rotas.comum import _usuario_assinante

router = APIRouter()


def _422(exc: Exception) -> HTTPException:
    return HTTPException(status_code=422, detail=str(exc))


# ------------------------------------------------------------------ perfil
@router.get("/api/perfil")
def perfil_ler(authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_assinante(authorization)
    return {"perfil": perfis.ler(usuario.tenant_id), "perfis": perfis.como_lista(), "perguntas": perfis.PERGUNTAS}


@router.put("/api/perfil")
def perfil_salvar(corpo: dict = Body(default={}), authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_assinante(authorization)
    try:
        return {"perfil": perfis.salvar(usuario.tenant_id, corpo.get("perfil"))}
    except ValueError as exc:
        raise _422(exc) from exc


@router.post("/api/perfil/onboarding")
def perfil_onboarding(corpo: dict = Body(default={}), authorization: str | None = Header(default=None)) -> dict:
    """Sugere o perfil pelas respostas; só salva se o usuário confirmar (salvar=true)."""
    usuario = _usuario_assinante(authorization)
    try:
        sugestao = perfis.sugerir_perfil(corpo.get("respostas") or {})
    except ValueError as exc:
        raise _422(exc) from exc
    if corpo.get("salvar") is True:
        perfis.salvar(usuario.tenant_id, sugestao["perfil_sugerido"])
        sugestao["salvo"] = True
    return sugestao


# ------------------------------------------------------------------ fornecedores
@router.get("/api/fornecedores")
def fornecedores_listar(authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_assinante(authorization)
    return {"fornecedores": fornecedores.listar(usuario.tenant_id)}


@router.post("/api/fornecedores")
def fornecedores_salvar(corpo: dict = Body(default={}), authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_assinante(authorization)
    try:
        return fornecedores.salvar_fornecedor(usuario.tenant_id, corpo)
    except (fornecedores.FornecedorInvalido, cofre.CofreIndisponivel) as exc:
        raise _422(exc) from exc


@router.delete("/api/fornecedores/{fornecedor_id}")
def fornecedores_excluir(fornecedor_id: str, authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_assinante(authorization)
    if not fornecedores.excluir(usuario.tenant_id, fornecedor_id):
        raise HTTPException(status_code=404, detail="Fornecedor não encontrado.")
    return {"excluido": True}


@router.post("/api/fornecedores/{fornecedor_id}/ocorrencias")
def fornecedores_ocorrencia(
    fornecedor_id: str, corpo: dict = Body(default={}), authorization: str | None = Header(default=None)
) -> dict:
    usuario = _usuario_assinante(authorization)
    try:
        return fornecedores.registrar_ocorrencia(usuario.tenant_id, fornecedor_id, corpo)
    except fornecedores.FornecedorInvalido as exc:
        raise _422(exc) from exc


@router.get("/api/fornecedores/{fornecedor_id}/alternativas")
def fornecedores_alternativas(
    fornecedor_id: str, produto: str | None = None, authorization: str | None = Header(default=None)
) -> dict:
    usuario = _usuario_assinante(authorization)
    try:
        return fornecedores.alternativas(usuario.tenant_id, fornecedor_id, produto)
    except fornecedores.FornecedorInvalido as exc:
        raise _422(exc) from exc


@router.post("/api/fornecedores/{fornecedor_id}/rascunho-cotacao")
def fornecedores_rascunho(
    fornecedor_id: str, corpo: dict = Body(default={}), authorization: str | None = Header(default=None)
) -> dict:
    usuario = _usuario_assinante(authorization)
    try:
        return fornecedores.rascunho_cotacao(usuario.tenant_id, fornecedor_id, corpo)
    except fornecedores.FornecedorInvalido as exc:
        raise _422(exc) from exc


# ------------------------------------------------------------------ memória da loja
@router.get("/api/memoria")
def memoria_listar(authorization: str | None = Header(default=None)) -> dict:
    """Tudo o que o Alfred lembra desta loja: o que foi ensinado e o que ele
    calculou do histórico (fornecedores e decisões)."""
    usuario = _usuario_assinante(authorization)
    return {"fatos": memoria_empresa.listar(usuario.tenant_id)}


@router.post("/api/memoria")
def memoria_ensinar(corpo: dict = Body(default={}), authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_assinante(authorization)
    try:
        return memoria_empresa.ensinar(usuario.tenant_id, corpo.get("texto"), corpo.get("tema") or "outro")
    except memoria_empresa.MemoriaInvalida as exc:
        raise _422(exc) from exc


@router.delete("/api/memoria/{n}")
def memoria_esquecer(n: int, authorization: str | None = Header(default=None)) -> dict:
    """Apaga um fato ensinado. O aprendido some ao apagar a origem (fornecedor ou decisões)."""
    usuario = _usuario_assinante(authorization)
    if not memoria_empresa.esquecer(usuario.tenant_id, n):
        raise HTTPException(status_code=404, detail="Fato não encontrado na memória (só o ensinado pode ser apagado).")
    return {"apagado": True}


# ------------------------------------------------------------------ integrações (cofre)
@router.get("/api/integracoes")
def integracoes_listar(authorization: str | None = Header(default=None)) -> dict:
    """Só o resumo mascarado: o token nunca volta ao navegador."""
    usuario = _usuario_assinante(authorization)
    try:
        return {"integracoes": cofre.resumo_integracoes(usuario.tenant_id)}
    except cofre.CofreIndisponivel as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.put("/api/integracoes/{servico}")
def integracoes_salvar(
    servico: str, corpo: dict = Body(default={}), authorization: str | None = Header(default=None)
) -> dict:
    usuario = _usuario_assinante(authorization)
    try:
        return cofre.guardar_credencial(usuario.tenant_id, servico, corpo)
    except ValueError as exc:
        raise _422(exc) from exc
    except cofre.CofreIndisponivel as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.delete("/api/integracoes/{servico}")
def integracoes_revogar(servico: str, authorization: str | None = Header(default=None)) -> dict:
    usuario = _usuario_assinante(authorization)
    try:
        cofre.revogar_credencial(usuario.tenant_id, servico)
    except ValueError as exc:
        raise _422(exc) from exc
    return {"revogada": True, "lembrete": "Revogue também o acesso no painel do marketplace."}
