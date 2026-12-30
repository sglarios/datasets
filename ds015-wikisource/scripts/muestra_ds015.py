"""Saca una muestra al azar de DS-015 ya limpio, en una franja de longitud, para etiquetarla a mano.

  python scripts/muestra_ds015.py --desde 100 --hasta 200 --n 50

Deja un CSV en notas/ con una columna `etiqueta` vacía: escribe J (joya) o B (basura).
Con --resultado lee el CSV ya etiquetado y resume.
"""
import argparse
import sys
import unicodedata
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import filtrar_ds015 as f  # noqa: E402


def limpio(datos, min_docs, conservar):
    df = f.cargar(datos)
    df["text"] = df["text"].map(lambda t: unicodedata.normalize("NFC", t))
    obra = df["title"].str.split("/").str[0]
    rotos = df["text"].map(f.es_teatro_roto) | (obra.str.contains(f.BOLETIN) & (df["text"].map(f.media_linea) < 40))
    df = df[~rotos].copy()
    df["text"] = df["text"].map(f.limpiar)
    conteo = df["text"].map(lambda t: {l.strip() for l in t.split("\n") if l.strip()}).explode().dropna().value_counts()
    quitar = set(conteo[(conteo >= min_docs) & (conteo.index.str.len() < 120)].index) - conservar
    df["text"] = df["text"].map(lambda t: "\n".join(l for l in t.split("\n") if l.strip() not in quitar)).map(f.compactar)
    return df[df["text"].str.len() > 0].drop_duplicates(subset=["lengua", "text"])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--desde", type=int, default=100)
    ap.add_argument("--hasta", type=int, default=200)
    ap.add_argument("--n", type=int, default=50)
    ap.add_argument("--semilla", type=int, default=2026)
    ap.add_argument("--resultado", action="store_true", help="resume un CSV ya etiquetado")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    csv = f.AQUI / "notas" / f"muestra_ds015_{args.desde}_{args.hasta}.csv"

    if args.resultado:
        # Excel guarda con punto y coma y LibreOffice suele hacerlo con comas: se detecta solo
        m = pd.read_csv(csv, sep=None, engine="python", encoding="utf-8-sig")
        e = m["etiqueta"].astype(str).str.strip().str.upper().str[0]
        print(e.value_counts().to_string())
        j = (e == "J").sum()
        print(f"\nJoyas: {j} de {e.isin(['J', 'B']).sum()} etiquetados ({100 * j / max(1, e.isin(['J', 'B']).sum()):.0f} %)")
        return

    conservar = set()
    if (f.AQUI / "notas" / "lineas_conservar_ds015.txt").exists():
        conservar = {l.strip() for l in (f.AQUI / "notas" / "lineas_conservar_ds015.txt").read_text(encoding="utf-8").splitlines() if l.strip()}
    df = limpio(f.AQUI / "datos" / "wikisource", 50, conservar)
    n = df["text"].str.len()
    franja = df[(n >= args.desde) & (n < args.hasta)]
    m = franja.sample(min(args.n, len(franja)), random_state=args.semilla)
    salida = pd.DataFrame({
        "etiqueta": "",
        "lengua": m["lengua"],
        "titulo": m["title"],
        "caracteres": m["text"].str.len(),
        "texto": m["text"].str.replace("\n", " ⏎ ", regex=False),
        "url": m["url"],
        "nota": "",
    })
    salida.to_csv(csv, sep=";", index=False, encoding="utf-8-sig")
    print(f"{len(franja)} documentos en la franja {args.desde}-{args.hasta}; muestra de {len(m)} en {csv}")


if __name__ == "__main__":
    main()
