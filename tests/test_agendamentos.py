"""Toda rota interna do agendador (/api/interno/...) tem um agendamento em
vercel.json, por GET (as rotas são GET e exigem CRON_SECRET, que a Vercel manda
no cabeçalho Authorization)."""

from __future__ import annotations

import json
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def test_toda_rota_interna_esta_agendada_por_get():
    rotas = set()
    for arquivo in (RAIZ / "src" / "rotas").glob("*.py"):
        rotas |= set(re.findall(r'@router\.get\("(/api/interno/[^"]+)"\)', arquivo.read_text(encoding="utf-8")))
    assert rotas, "nenhuma rota interna encontrada"
    agendados = json.loads((RAIZ / "vercel.json").read_text())["schedules"]
    por_caminho = {a["path"]: a for a in agendados.values()}
    assert rotas == set(por_caminho), (rotas, set(por_caminho))
    for caminho, agenda in por_caminho.items():
        assert agenda.get("requestMethod") == "GET", caminho
        assert len(agenda["schedule"].split()) == 5, caminho
