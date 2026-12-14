"""Monta o zip de entrega da avaliação comercial do Alfred.

Uso: python montar_zip.py <pasta_render> <arquivo.zip>
<pasta_render> é a saída de montar_slides.js (subpastas slides/ e diagramas/).
"""
import sys
import zipfile
from pathlib import Path

AQUI = Path(__file__).resolve().parent
AV = AQUI.parent
RAIZ = "Alfred_IA_Avaliacao_comercial"


def main(render: Path, destino: Path) -> None:
    grupos = {
        "01_slides": sorted((render / "slides").glob("*")),
        "02_graficos": sorted((AV / "visual/graficos").glob("*")),
        "03_diagramas": sorted((render / "diagramas").glob("*")) + sorted((AQUI / "diagramas").glob("*.mmd")),
        "04_dashboard": [AV / "visual/dashboard.html"],
        "05_dados": sorted((AV / "visual/dados").glob("*.csv")),
        "06_relatorios": sorted(p for p in AV.glob("0*") if p.suffix in {".md", ".csv"}) + [AV / "visual/LEIA-ME.md"],
        "07_plano_agentes": sorted((AV / "plano_agentes").glob("*")),
    }
    faltando = [str(p) for ps in grupos.values() for p in ps if not p.is_file()]
    assert not faltando, f"arquivos ausentes: {faltando}"
    with zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(AQUI / "LEIA-ME.md", f"{RAIZ}/LEIA-ME.md")
        for pasta, arquivos in grupos.items():
            for p in arquivos:
                nome = "LEIA-ME_visual.md" if p.name == "LEIA-ME.md" else p.name
                z.write(p, f"{RAIZ}/{pasta}/{nome}")
    with zipfile.ZipFile(destino) as z:
        print(destino, len(z.namelist()), "arquivos")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
