"""Limpia y filtra DS-015 (Wikimedia Wikisource, volcado 20231201) y mide su tamaño.

Aplica, en este orden, el catálogo de notas/catalogo_basura_ds015.md:

  1. Quita documentos rotos: teatro en tablas wiki sin diálogos e índices de boletines.
  2. Limpia el texto: plantillas {{...}}, etiquetas HTML (<br> pasa a salto de línea),
     etiquetas <pages>, marcado de tablas wiki, enlaces interwiki y palabras partidas.
  3. Quita las líneas de navegación que se repiten en muchos documentos.
  4. Quita los duplicados exactos (deja una copia).
  5. Quita los documentos que comparten algún 13-grama con el examen de BPB.
  6. Opcional: aplica el umbral de longitud y cuenta tokens con el tokenizador oficial.

Sin --umbral solo informa, para poder decidir el umbral con datos. Ejemplos, desde
la carpeta ds015-wikisource:

  python scripts/filtrar_ds015.py
  python scripts/filtrar_ds015.py --umbral 200

Necesita un clon de parametro-golfo (tokenizador y examen). Por defecto lo busca
junto a este repositorio; si está en otro sitio, usa --parametro-golfo.
"""
import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path

import pandas as pd

LENGUAS = ["es", "ca", "gl", "eu"]
AQUI = Path(__file__).resolve().parent.parent  # carpeta ds015-wikisource
PARAMETRO_GOLFO = AQUI.parent.parent / "parametro-golfo"  # clon hermano de este repositorio


def tokenizador(pg):
    return pg / "tokenizer" / "spanislm-16k-baseline" / "tokenizer.json"


def examen(pg):
    return pg / "evals" / "bpb_heldout" / "data"

BOLETIN = re.compile(r"Diario Oficial|Gaceta|Bolet[íi]n Oficial|Registro Nacional|Registro Oficial")
LINEA_TABLA = re.compile(r"^\s*(\{\||\|\}|\|-|\|\+|\|)", flags=re.M)
PLANTILLA = re.compile(r"\{\{.*?\}\}", flags=re.S)
SALTO = re.compile(r"<br\s*/?\s*>", flags=re.I)
ETIQUETA = re.compile(r"</?[a-zA-Z][^>]{0,500}>")
INTERWIKI = re.compile(r"^[a-z]{2,3}(-[a-z]+)?:\S.{0,200}$")
PALABRA_PARTIDA = re.compile(r"(?<=\w)-\n(?=[a-záéíóúüñçàèòïl·]+)")


def cargar(datos):
    partes = []
    for lengua in LENGUAS:
        f = datos / f"20231201.{lengua}" / "train-00000-of-00001.parquet"
        partes.append(pd.read_parquet(f).assign(lengua=lengua))
    return pd.concat(partes, ignore_index=True)


def media_linea(texto):
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    return sum(len(l) for l in lineas) / max(1, len(lineas))


def es_teatro_roto(texto):
    # Actos de comedias cuyo diálogo se perdió: solo quedan acotaciones en celdas de tabla.
    return "colspan=" in texto and len(LINEA_TABLA.findall(texto)) >= 3


def limpiar(texto):
    texto = PLANTILLA.sub("", texto)
    texto = SALTO.sub("\n", texto)
    texto = ETIQUETA.sub("", texto)  # incluye <pages ... />, que puede ocupar varias líneas
    lineas = []
    for linea in texto.split("\n"):
        s = linea.strip()
        if s in ("{|", "|}", "|-") or INTERWIKI.match(s):
            continue
        # |colspan=2|texto  ->  texto
        lineas.append(re.sub(r"^\|(?:[a-z]+=\S+\|)?", "", s) if s.startswith("|") else linea)
    texto = "\n".join(lineas)
    return PALABRA_PARTIDA.sub("", texto)


def compactar(texto):
    texto = "\n".join(l.rstrip() for l in texto.split("\n"))
    return re.sub(r"\n{3,}", "\n\n", texto).strip()


def resumen(df, paso):
    r = df.groupby("lengua").agg(docs=("text", "size"), caracteres=("text", lambda t: int(t.str.len().sum())))
    r = r.reindex(LENGUAS).fillna(0).astype(int)
    r.loc["total"] = r.sum()
    r.columns = pd.MultiIndex.from_product([[paso], r.columns])
    return r


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--datos", type=Path, default=AQUI / "datos" / "wikisource")
    ap.add_argument("--salida", type=Path, default=AQUI / "resultados")
    ap.add_argument("--parametro-golfo", type=Path, default=PARAMETRO_GOLFO, help="clon de cervanteslabs/parametro-golfo")
    ap.add_argument("--min-docs", type=int, default=50, help="una línea es navegación si sale en al menos N documentos")
    ap.add_argument("--conservar", type=Path, default=AQUI / "notas" / "lineas_conservar_ds015.txt",
                    help="líneas repetidas que NO se quitan, una por línea")
    ap.add_argument("--umbral", type=int, help="quita los documentos limpios con menos caracteres que esto")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # la consola de Windows no usa UTF-8 por defecto
    args.salida.mkdir(parents=True, exist_ok=True)

    df = cargar(args.datos)
    df["text"] = df["text"].map(lambda t: unicodedata.normalize("NFC", t))
    pasos = [resumen(df, "0 original")]

    # 1. Documentos rotos
    teatro = df["text"].map(es_teatro_roto)
    obra = df["title"].str.split("/").str[0]
    indice = obra.str.contains(BOLETIN) & (df["text"].map(media_linea) < 40)
    print(f"Teatro sin diálogos: {teatro.sum()} docs · índices de boletines: {indice.sum()} docs")
    df = df[~(teatro | indice)].copy()
    pasos.append(resumen(df, "1 sin rotos"))

    # 2. Limpieza de marcado
    df["text"] = df["text"].map(limpiar)
    pasos.append(resumen(df, "2 sin marcado"))

    # 3. Líneas de navegación repetidas
    conteo = (df["text"].map(lambda t: {l.strip() for l in t.split("\n") if l.strip()})
              .explode().dropna().value_counts())
    repetidas = conteo[(conteo >= args.min_docs) & (conteo.index.str.len() < 120)]
    conservar = set()
    if args.conservar.exists():
        conservar = {l.strip() for l in args.conservar.read_text(encoding="utf-8").splitlines() if l.strip()}
    quitar = set(repetidas.index) - conservar
    repetidas.rename_axis("linea").rename("documentos").to_frame().assign(
        se_quita=lambda x: x.index.isin(quitar)).to_csv(args.salida / "lineas_repetidas.csv", encoding="utf-8")
    print(f"Líneas repetidas en ≥ {args.min_docs} docs: {len(repetidas)} ({len(conservar & set(repetidas.index))} conservadas a mano)")
    df["text"] = df["text"].map(lambda t: "\n".join(l for l in t.split("\n") if l.strip() not in quitar))
    df["text"] = df["text"].map(compactar)
    df = df[df["text"].str.len() > 0]
    pasos.append(resumen(df, "3 sin navegación"))

    # 4. Duplicados exactos
    df = df.drop_duplicates(subset=["lengua", "text"])
    pasos.append(resumen(df, "4 sin duplicados"))

    # 5. Descontaminación: fuera todo documento que comparta algún 13-grama con el examen de BPB,
    #    con el mismo cálculo que la herramienta oficial (NFC, casefold, \w+, hash blake2b de 64 bits)
    #    y el mismo criterio que parametro-golfo-train (unión de los 13-gramas de las cuatro lenguas).
    sys.path.insert(0, str(examen(args.parametro_golfo).parent / "tools"))
    from check_bpb_contamination import doc_grams
    gramas_examen = set()
    for lengua in LENGUAS:
        with open(examen(args.parametro_golfo) / f"bpb_{lengua}.jsonl", encoding="utf-8") as fh:
            for linea in fh:
                if linea.strip():
                    gramas_examen |= doc_grams(json.loads(linea)["text"])
    contaminado = df["text"].map(lambda t: not doc_grams(t).isdisjoint(gramas_examen))
    df.loc[contaminado, ["lengua", "title", "url"]].to_csv(args.salida / "descontaminados.csv", index=False, encoding="utf-8")
    print(f"13-gramas del examen: {len(gramas_examen)} · documentos que comparten alguno: {contaminado.sum()}")
    df = df[~contaminado]
    pasos.append(resumen(df, "5 descontaminado"))

    print("\nDocumentos y caracteres tras cada paso:")
    with pd.option_context("display.width", 250, "display.max_columns", 20):
        print(pd.concat(pasos, axis=1))

    # Ayuda para decidir el umbral, sobre el texto ya limpio
    n = df["text"].str.len()
    filas = []
    for u in (50, 100, 200, 300, 500, 1000):
        corto = n < u
        fila = {"umbral": u, "docs que se van": f"{100 * corto.mean():.1f} %",
                "texto que se va": f"{100 * n[corto].sum() / n.sum():.2f} %"}
        for lengua in LENGUAS:
            m = df["lengua"] == lengua
            fila[f"docs {lengua}"] = f"{100 * corto[m].mean():.1f} %"
        filas.append(fila)
    print("\nSi el umbral fuera...")
    print(pd.DataFrame(filas).to_string(index=False))

    if args.umbral is None:
        print("\nSin --umbral: no se guarda nada más ni se cuentan tokens.")
        return

    df = df[df["text"].str.len() >= args.umbral]
    pasos.append(resumen(df, f"6 umbral {args.umbral}"))

    from tokenizers import Tokenizer
    tok = Tokenizer.from_file(str(tokenizador(args.parametro_golfo)))
    df["tokens"] = [len(e.ids) for e in tok.encode_batch(df["text"].tolist(), add_special_tokens=False)]
    tabla = df.groupby("lengua").agg(docs=("text", "size"), caracteres=("text", lambda t: int(t.str.len().sum())),
                                     tokens=("tokens", "sum")).reindex(LENGUAS)
    tabla.loc["total"] = tabla.sum()
    tabla["tokens_con_eos"] = tabla["tokens"] + tabla["docs"]  # un <eos> por documento, como en el corpus del proyecto
    tabla["caracteres_por_token"] = (tabla["caracteres"] / tabla["tokens"]).round(2)
    print(f"\nTamaño tras el filtrado (umbral {args.umbral}), tokenizador spanislm-16k-baseline:")
    print(tabla.to_string())
    tabla.to_csv(args.salida / f"tamano_umbral_{args.umbral}.csv", encoding="utf-8")
    for lengua in LENGUAS:
        df[df["lengua"] == lengua].drop(columns="lengua").to_parquet(args.salida / f"ds015_{lengua}_limpio.parquet", index=False)
    print(f"\nGuardado en {args.salida}")


if __name__ == "__main__":
    main()
