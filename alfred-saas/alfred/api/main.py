"""Esqueleto da API. `/health` é plumbing da Fase 0; `/calculadora` é o
primeiro endpoint de negócio de verdade — mesma lógica usada pela CLI
(`alfred calculadora`) e, depois, pela IA via tool use. Autenticação por
tenant (seção 9 do prompt original) ainda chega na Fase 6 — por ora este
endpoint é aberto, igual ao /health.
"""

from __future__ import annotations

from fastapi import FastAPI

from alfred.engine.calculadora import CalculadoraEntrada, CalculadoraResultado, calcular

app = FastAPI(title="Alfred API")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/calculadora")
def calculadora(entrada: CalculadoraEntrada) -> CalculadoraResultado:
    return calcular(entrada)
