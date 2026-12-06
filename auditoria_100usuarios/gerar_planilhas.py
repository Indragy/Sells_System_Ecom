"""Gera planilhas fictícias para a auditoria (nunca dados reais).

Tamanhos:
- pequeno: as planilhas de exemplo do repositório (data/);
- medio:   500 SKUs, 90 dias;
- maximo:  vendas.csv logo abaixo de 4 MB (limite por arquivo);
- zip:     vendas.csv perto de 40 MB descompactado, ZIP <= 4 MB.
"""

from __future__ import annotations

import io
import shutil
import sys
import zipfile
from datetime import date, timedelta
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
SAIDA = AQUI / "dados"
CANAIS = ("Mercado Livre", "Shopee", "Site próprio")
LIMITE = 4 * 1024 * 1024


def estoque_e_fornecedores(n_skus: int, rng) -> tuple[str, str]:
    est = ["sku,produto,estoque_atual"] + [f"SKU{i:05d},Produto {i},{int(rng.integers(0, 400))}" for i in range(n_skus)]
    forn = ["sku,fornecedor,lead_time_dias,quantidade_minima_pedido,custo_unitario"]
    for i in range(n_skus):
        for f in ("Alfa", "Beta"):
            forn.append(
                f"SKU{i:05d},{f},{int(rng.integers(5, 30))},{int(rng.integers(1, 50))},{rng.uniform(5, 80):.2f}"
            )
    return "\n".join(est) + "\n", "\n".join(forn) + "\n"


def vendas(n_skus: int, dias: int, rng, limite_bytes: int | None) -> str:
    linhas = ["data,sku,canal,quantidade,preco_unitario"]
    total = len(linhas[0]) + 1
    inicio = date(2026, 12, 1) - timedelta(days=dias)
    precos = rng.uniform(20, 200, n_skus)
    for d in range(dias):
        dia = (inicio + timedelta(days=d)).isoformat()
        for i in range(n_skus):
            for canal in CANAIS:
                if rng.random() < 0.55:
                    continue
                linha = f"{dia},SKU{i:05d},{canal},{int(rng.integers(1, 9))},{precos[i]:.2f}"
                tamanho = len(linha.encode("utf-8")) + 1  # bytes, não caracteres ("ó" ocupa 2)
                if limite_bytes and total + tamanho > limite_bytes:
                    return "\n".join(linhas) + "\n"
                linhas.append(linha)
                total += tamanho
    return "\n".join(linhas) + "\n"


def gravar(nome: str, arquivos: dict[str, str]) -> None:
    pasta = SAIDA / nome
    pasta.mkdir(parents=True, exist_ok=True)
    for arq, texto in arquivos.items():
        (pasta / arq).write_text(texto, encoding="utf-8")
    tamanhos = {a: f"{(pasta / a).stat().st_size / 1024 / 1024:.2f} MB" for a in arquivos}
    texto_vendas = arquivos.get("vendas.csv", "")
    print(nome, tamanhos, "linhas de venda:", texto_vendas.count("\n") - 1)


def main() -> None:
    rng = np.random.default_rng(42)
    if SAIDA.exists():
        shutil.rmtree(SAIDA)
    (SAIDA / "pequeno").mkdir(parents=True)
    for arq in ("vendas.csv", "estoque.csv", "fornecedores.csv"):
        shutil.copy(RAIZ / "data" / arq, SAIDA / "pequeno" / arq)
    print("pequeno: data/ do repositório")

    est, forn = estoque_e_fornecedores(500, rng)
    gravar("medio", {"vendas.csv": vendas(500, 90, rng, None), "estoque.csv": est, "fornecedores.csv": forn})

    est, forn = estoque_e_fornecedores(3000, rng)
    gravar(
        "maximo", {"vendas.csv": vendas(3000, 180, rng, LIMITE - 1024), "estoque.csv": est, "fornecedores.csv": forn}
    )

    # ZIP: o maior vendas.csv cujo ZIP (com estoque e fornecedores) cabe em 4 MB e descompacta até 40 MB.
    est, forn = estoque_e_fornecedores(5000, rng)
    texto = vendas(5000, 365, rng, 39 * 1024 * 1024)
    while True:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            z.writestr("vendas.csv", texto)
            z.writestr("estoque.csv", est)
            z.writestr("fornecedores.csv", forn)
        if buf.tell() <= LIMITE:
            break
        texto = texto[: int(len(texto) * 0.85)].rsplit("\n", 1)[0] + "\n"
    (SAIDA / "zip").mkdir(parents=True)
    (SAIDA / "zip" / "planilhas.zip").write_bytes(buf.getvalue())
    print(
        f"zip: {buf.tell() / 1024 / 1024:.2f} MB compactado, vendas {len(texto.encode()) / 1024 / 1024:.1f} MB "
        f"descompactado, {texto.count(chr(10)) - 1} linhas, 5000 SKUs"
    )


if __name__ == "__main__":
    sys.exit(main())
