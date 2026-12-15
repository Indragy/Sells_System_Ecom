"""Cache de login (src/auth.py) com milhares de contas (item 11)."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import auth as auth_mod  # noqa: E402


def test_cache_de_login_poda_vencidos_e_mais_antigos_sem_zerar_tudo():
    # Item 11: antes o cache era zerado inteiro ao passar de 1.000 contas.
    cache = {f"v{i}": (5.0, i) for i in range(3)} | {f"ok{i}": (100.0, i) for i in range(5)}
    auth_mod._podar_cache(cache, agora=10.0, maximo=6)
    assert set(cache) == {f"ok{i}" for i in range(5)}  # só os vencidos saíram
    cache |= {"ok5": (100.0, 5)}
    auth_mod._podar_cache(cache, agora=10.0, maximo=6)
    assert len(cache) == 5 and "ok0" not in cache  # sem vencidos: sai o mais antigo
