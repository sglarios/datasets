"""Ayuda a revisar las líneas repetidas que filtrar_ds015.py quitaría.

  python scripts/revisar_lineas_ds015.py --generar
      Crea notas/revision_lineas_ds015.csv con una sugerencia por línea:
      C = conservar (es contenido) o Q = quitar (es navegación).
      Si no estás de acuerdo, escribe C o Q en la columna `decision`.

  python scripts/revisar_lineas_ds015.py --aplicar
      Escribe notas/lineas_conservar_ds015.txt con las líneas que se conservan
      (la decisión si la hay, si no la sugerencia). filtrar_ds015.py lo lee solo.
"""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd

AQUI = Path(__file__).resolve().parent.parent
REPETIDAS = AQUI / "resultados" / "lineas_repetidas.csv"
REVISION = AQUI / "notas" / "revision_lineas_ds015.csv"
CONSERVAR = AQUI / "notas" / "lineas_conservar_ds015.txt"

ROMANO = r"[IVXLC]+"
REGLAS = [
    # (motivo, patrón): si la línea entera encaja, se sugiere conservar
    ("numeración de capítulo, estrofa o sección", rf"^(-\s*)?({ROMANO}|\d{{1,3}})\.?(\s*-)?$"),
    ("encabezado de capítulo, escena o artículo", rf"^(cap[íi]tulo|escena|art[íi]culo|article)\s+({ROMANO}|\d+|únic)\.?$"),
    ("encabezado de capítulo (euskera)", r"^\d+\.\s*atala$"),
    ("diálogo", r"^-\s*[¿¡]?.{1,25}[.?!]$"),
    ("diálogo", r"^Ella dijo:$"),
    ("fórmula de cierre de cada noche", r"^En este momento de su narración, Schehrazada"),
    ("fórmula de discurso", r"^(Gracias por escuchar|Buenos [Dd][íi]as)\.$"),
    ("fórmula jurídica", r"^(CONSIDERANDO|Considerando|DECRETA|DECRETO|TRANSITORIOS|Preámbulo|Ante mí|El Consejo de Seguridad|El Conseller d’Administració Pública|Al margen un sello)\b"),
    ("firma de un decreto", r"^(Rivadavia|Julián S\. de Agüero|Heras|JOAN LERMA I BLASCO)\.?$"),
    ("parte del texto", r"^(FIN|\* \* \*|Tornada|VILLANCICO|\.\.\.|\[\.\.\.\]|Los que hablan en ella son los siguientes:)$"),
]


def sugerir(linea):
    for motivo, patron in REGLAS:
        if re.search(patron, linea, flags=re.I if "cap" in patron else 0):
            return "C", motivo
    return "Q", "navegación o título repetido"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--generar", action="store_true")
    g.add_argument("--aplicar", action="store_true")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    if args.generar:
        if REVISION.exists():
            sys.exit(f"{REVISION} ya existe: no lo piso para no perder tus decisiones.")
        r = pd.read_csv(REPETIDAS, encoding="utf-8")
        s = r["linea"].map(sugerir)
        out = pd.DataFrame({"sugerencia": s.str[0], "decision": "", "motivo": s.str[1],
                            "documentos": r["documentos"], "linea": r["linea"]})
        out.to_csv(REVISION, sep=";", index=False, encoding="utf-8-sig")
        print(out["sugerencia"].value_counts().to_string())
        print(f"\nRevisión en {REVISION}")
        return

    r = pd.read_csv(REVISION, sep=";", encoding="utf-8-sig", keep_default_na=False)
    final = r["decision"].str.strip().str.upper().where(r["decision"].str.strip() != "", r["sugerencia"])
    conservar = r.loc[final == "C", "linea"]
    CONSERVAR.write_text("\n".join(conservar) + "\n", encoding="utf-8")
    print(f"{len(conservar)} líneas se conservan, {int((final == 'Q').sum())} se quitan. Guardado en {CONSERVAR}")


if __name__ == "__main__":
    main()
