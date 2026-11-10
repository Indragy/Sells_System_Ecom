"""Transforma a resposta do chat (markdown) em texto bom de ouvir: sem
tabelas, blocos de código, símbolos de formatação nem links crus. A resposta
completa continua sempre no chat — a fala é um resumo do que está escrito."""

from __future__ import annotations

import re

LIMITE_CARACTERES = 700


def limpar_para_fala(markdown: str, limite: int = LIMITE_CARACTERES) -> str:
    texto = markdown or ""
    texto = re.sub(r"```.*?```", " ", texto, flags=re.S)  # blocos de código
    linhas = []
    for linha in texto.splitlines():
        crua = linha.strip()
        if crua.startswith("|") or re.fullmatch(r"[-|:\s]+", crua or "x"):
            continue  # tabelas markdown (e a linha separadora)
        crua = re.sub(r"^#{1,6}\s*", "", crua)  # títulos
        crua = re.sub(r"^[-*+]\s+", "", crua)  # marcadores de lista
        crua = re.sub(r"^\d+[.)]\s+", "", crua)  # listas numeradas
        linhas.append(crua)
    texto = " ".join(linha for linha in linhas if linha)
    texto = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", texto)  # imagens
    texto = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", texto)  # links: fica só o texto
    texto = re.sub(r"https?://\S+", " ", texto)
    texto = re.sub(r"[*_`~>#]", "", texto)
    texto = re.sub(r"R\$\s*([\d.,]+)", r"\1 reais", texto)  # "R$ 1.200,00" -> "1.200,00 reais"
    texto = texto.replace("R$", "reais").replace("%", " por cento")
    texto = re.sub(r"\s+", " ", texto).strip()
    if len(texto) > limite:
        corte = texto[:limite]
        fim_frase = max(corte.rfind(". "), corte.rfind("! "), corte.rfind("? "))
        texto = corte[: fim_frase + 1] if fim_frase > limite // 3 else corte.rsplit(" ", 1)[0] + "..."
        texto += " O restante está no chat."
    return texto


def dividir_em_frases(texto: str, minimo: int = 25) -> list[str]:
    """Quebra o texto falado em frases (junta as muito curtas com a seguinte),
    para gerar e tocar uma de cada vez."""
    pedacos = [p.strip() for p in re.split(r"(?<=[.!?;:])\s+", texto or "") if p.strip()]
    frases: list[str] = []
    for pedaco in pedacos:
        if frases and len(frases[-1]) < minimo:
            frases[-1] = f"{frases[-1]} {pedaco}"
        else:
            frases.append(pedaco)
    return frases
