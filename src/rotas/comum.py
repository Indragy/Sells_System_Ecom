"""Peças compartilhadas pelas rotas: pastas, limites de upload, login/assinatura e leitura das planilhas enviadas."""

from __future__ import annotations

import io
import json
import os
from pathlib import Path

from fastapi import HTTPException, Request, UploadFile

from assinatura import (
    AssinaturaIndisponivel,
    acesso_liberado,
)
from auth import (
    AuthIndisponivel,
    NaoAutenticado,
    Usuario,
    obter_usuario,
)
from forecast import carregar_calendario_comercial
from historico import (
    HistoricoIndisponivel,
)
from ingest import (
    identificar_planilha_por_conteudo,
)
from registro import registrar

ROOT_DIR = Path(__file__).resolve().parents[2]
PUBLIC_DIR = ROOT_DIR / "public"

# Calendário comercial (Fase 2, item 1.5): lido uma única vez na importação
# do módulo, igual a `ai_report._carregar_conhecimento_dominio` — arquivo
# ausente/ilegível devolve lista vazia (ver `forecast.carregar_calendario_comercial`),
# nunca quebra o cold start. Editável pelo cliente em data/calendario_comercial.json;
# o fator de cada evento é sempre calculado do histórico de vendas, nunca
# hardcoded aqui.
EVENTOS_COMERCIAIS = carregar_calendario_comercial(ROOT_DIR / "data" / "calendario_comercial.json")

MAX_ARQUIVOS = 3
# Limites de envio (configuráveis). Na Vercel cada envio cabe em ~4,5 MB no
# total; por isso o padrão é 4 MB por arquivo, e planilhas maiores vão
# compactadas em .zip (CSV costuma ficar 5 a 10 vezes menor) — dentro do
# .zip cada planilha pode ter até 40 MB descompactada.
_MB = 1024 * 1024
MAX_BYTES_POR_ARQUIVO = int(float(os.environ.get("ALFRED_MAX_MB_ARQUIVO", "4")) * _MB)
MAX_BYTES_ZIP = int(float(os.environ.get("ALFRED_MAX_MB_ZIP", "4")) * _MB)
MAX_BYTES_DESCOMPACTADO = int(float(os.environ.get("ALFRED_MAX_MB_DESCOMPACTADO", "40")) * _MB)
EXTENSOES_ACEITAS = (".csv", ".xlsx", ".xls", ".zip")


def arquivo_grande_demais(nome: str, limite_bytes: int, zip_: bool = False) -> HTTPException:
    """400 que explica o limite e o que fazer (compactar em .zip)."""
    limite = f"{limite_bytes / _MB:g} MB"
    if zip_:
        dica = "Envie as planilhas em mais de um .zip, ou só os últimos 90 dias de vendas."
    else:
        dica = (
            "Compacte as planilhas num arquivo .zip (clique com o botão direito > Enviar para > Pasta "
            "compactada): uma planilha CSV costuma ficar de 5 a 10 vezes menor."
        )
    return HTTPException(status_code=400, detail=f"O arquivo '{nome}' passa do limite de {limite}. {dica}")


def _indisponivel(exc: Exception) -> HTTPException:
    """501 com mensagem para o cliente; o motivo técnico (qual variável falta)
    vai só para o registro do servidor."""
    registrar("aviso", "recurso_indisponivel", excecao=exc)
    return HTTPException(
        status_code=501,
        detail="Este recurso ainda não está disponível nesta instalação do Alfred. Fale com o suporte.",
    )


def _usuario_autenticado(authorization: str | None) -> Usuario:
    """Dono da requisição (ver src/auth.py). 401 sem sessão válida, 503 se o
    serviço de login não responder — nunca deixa passar sem usuário."""
    try:
        return obter_usuario(authorization)
    except NaoAutenticado as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except AuthIndisponivel as exc:
        registrar("erro", "login_indisponivel", excecao=exc)
        raise HTTPException(
            status_code=503, detail="O serviço de login está fora do ar. Tente de novo em instantes."
        ) from exc


_MENSAGENS_PAYWALL = {
    "sem_assinatura": (
        "Sua conta está pronta. Para analisar as planilhas da sua empresa, ative a assinatura — "
        "o pagamento é feito com segurança pelo Stripe."
    ),
    "pagamento_pendente": "O último pagamento não foi aprovado. Atualize o cartão para continuar usando o Alfred.",
    "cancelada": "Sua assinatura foi encerrada. Assine de novo para voltar a usar o Alfred.",
    "plano_invalido": "A assinatura desta conta não é de um plano do Alfred. Fale com o suporte.",
    "cobranca_indisponivel": (
        "A assinatura ainda não está disponível neste endereço. Fale com o suporte do Alfred para liberar seu acesso."
    ),
}


def _usuario_assinante(authorization: str | None) -> Usuario:
    """Usuário logado E com assinatura ativa (ou em teste grátis). 402 com o
    motivo e o caminho para resolver quando não tem — nunca libera por
    padrão se não conseguir confirmar o pagamento (503)."""
    usuario = _usuario_autenticado(authorization)
    try:
        liberado, motivo = acesso_liberado(usuario.tenant_id)
    except (AssinaturaIndisponivel, HistoricoIndisponivel) as exc:
        registrar("erro", "assinatura_indisponivel", excecao=exc, usuario=usuario.id)
        raise HTTPException(
            status_code=503, detail="Não consegui confirmar sua assinatura agora. Tente de novo."
        ) from exc
    except Exception as exc:
        registrar("erro", "assinatura_erro_inesperado", excecao=exc, usuario=usuario.id)
        raise HTTPException(
            status_code=503, detail="Não consegui confirmar sua assinatura agora. Tente de novo."
        ) from exc
    if not liberado:
        raise HTTPException(status_code=402, detail={"codigo": motivo, "mensagem": _MENSAGENS_PAYWALL[motivo]})
    return usuario


def _url_publica(request: Request) -> str:
    """Endereço público do app para os links de volta do Stripe."""
    configurada = os.environ.get("ALFRED_URL_PUBLICA")
    if configurada:
        return configurada.rstrip("/")
    return str(request.base_url).rstrip("/")


def _validar_uploads(arquivos: list[UploadFile]) -> None:
    if len(arquivos) > MAX_ARQUIVOS:
        raise HTTPException(status_code=400, detail=f"Envie no máximo {MAX_ARQUIVOS} arquivos.")
    for arquivo in arquivos:
        nome = (arquivo.filename or "").lower()
        if not nome.endswith(EXTENSOES_ACEITAS):
            raise HTTPException(
                status_code=400,
                detail=f"Arquivo '{arquivo.filename}' não é um formato aceito ({', '.join(EXTENSOES_ACEITAS)}).",
            )


def _classificar_arquivos(conteudos: dict[str, bytes]) -> dict[str, tuple[str, bytes]]:
    """Identifica qual arquivo é qual planilha. Primeiro tenta pelo nome
    (rápido e sem ambiguidade); para o que sobrar sem nome reconhecido, tenta
    de novo olhando as colunas de dentro do arquivo (ver
    ingest.identificar_planilha_por_conteudo) — assim um arquivo baixado com
    qualquer nome (ex. "Planilha1.xlsx") ainda é aceito, desde que as
    colunas batam com uma das 3 planilhas esperadas. Guarda o nome original
    (não só os bytes) porque a extensão dele decide, mais adiante, se é lido
    como .csv ou Excel (ver ingest._ler_planilha)."""
    mapeado: dict[str, tuple[str, bytes]] = {}
    sem_nome_reconhecido: dict[str, bytes] = {}
    for nome, dados in conteudos.items():
        if "venda" in nome:
            mapeado["vendas"] = (nome, dados)
        elif "estoque" in nome:
            mapeado["estoque"] = (nome, dados)
        elif "fornecedor" in nome:
            mapeado["fornecedores"] = (nome, dados)
        else:
            sem_nome_reconhecido[nome] = dados

    for nome, dados in sem_nome_reconhecido.items():
        if mapeado.keys() >= {"vendas", "estoque", "fornecedores"}:
            break
        categoria = identificar_planilha_por_conteudo(nome, dados)
        if categoria and categoria not in mapeado:
            mapeado[categoria] = (nome, dados)

    return mapeado


def _buffer_com_nome(nome_e_dados: tuple[str, bytes]) -> io.BytesIO:
    nome, dados = nome_e_dados
    buffer = io.BytesIO(dados)
    buffer.name = nome  # ingest._ler_planilha decide csv/Excel por esta extensão
    return buffer


def _parse_json_seguro(texto: str, padrao):
    try:
        return json.loads(texto) if texto else padrao
    except (json.JSONDecodeError, TypeError):
        return padrao
