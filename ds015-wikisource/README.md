# DS-015 · Wikimedia Wikisource (es, ca, gl, eu)

Auditoría de [`wikimedia/wikisource`](https://huggingface.co/datasets/wikimedia/wikisource), volcado `20231201`, commit `f31a033f5f3d2107b3e864e578710df104a00baa`, para la fila DS-015 del [registro de datasets](https://github.com/cervanteslabs/registro-datos).

## Resultado

Tras el filtrado quedan **36.989 documentos, 387,5 M de caracteres y ~105,5 M de tokens** con el tokenizador `spanislm-16k-baseline` de [parametro-golfo](https://github.com/cervanteslabs/parametro-golfo), sin contar `<eos>`.

| Lengua | Docs | Caracteres | Tokens |
|---|---:|---:|---:|
| es | 34.431 | 357,0 M | 96,2 M |
| ca | 1.101 | 8,1 M | 2,5 M |
| gl | 714 | 5,8 M | 1,7 M |
| eu | 743 | 16,6 M | 5,1 M |
| **Total** | **36.989** | **387,5 M** | **105,5 M** |

## Qué se filtra

El detalle de cada tipo de basura, cuántos documentos afecta y por qué se decidió así está en el [catálogo](notas/catalogo_basura_ds015.md). En resumen, sobre los 40.730 documentos originales:

| Paso | Docs | Caracteres |
|---|---:|---:|
| Original | 40.730 | 400,2 M |
| 1. Fuera 125 actos de teatro sin diálogos y 209 índices de boletines | 40.396 | 399,9 M |
| 2. Limpieza de HTML, plantillas, `<pages>`, tablas wiki, interwiki y palabras partidas | 40.396 | 399,3 M |
| 3. Fuera 257 líneas de navegación repetidas (se conservan 142 [revisadas a mano](notas/revision_lineas_ds015.csv)) | 40.297 | 397,5 M |
| 4. Deduplicación exacta | 39.958 | 397,0 M |
| 5. Fuera los docs con algún 13-grama del examen BPB v1.2 ([lista](resultados/descontaminados.csv)) | 39.873 | 387,8 M |
| 6. Umbral de 200 caracteres | 36.989 | 387,5 M |

El umbral se eligió con una [muestra etiquetada a mano](notas/muestra_ds015_100_200.csv) de 50 documentos entre 100 y 200 caracteres (J = joya, B = basura): solo 3 tenían valor, los tres poemas breves. La muestra se regenera igual con `python scripts/muestra_ds015.py` (semilla fija) y se resume con `--resultado`.

## Reproducir

Necesitas Python 3.12 y un clon de [parametro-golfo](https://github.com/cervanteslabs/parametro-golfo) junto a este repositorio (o pasar su ruta con `--parametro-golfo`). Desde esta carpeta:

```bash
python -m pip install -r requirements.txt
python scripts/descargar_ds015.py               # unos 231 MB en datos/
python scripts/filtrar_ds015.py                 # informe por pasos y tabla de umbrales
python scripts/filtrar_ds015.py --umbral 200    # además cuenta tokens (unos 15 minutos)
```

| Fichero | Para qué |
|---|---|
| `scripts/filtrar_ds015.py` | Aplica el catálogo y mide el tamaño |
| `scripts/revisar_lineas_ds015.py` | Genera y aplica la revisión de líneas repetidas |
| `scripts/muestra_ds015.py` | Saca una muestra por franja de longitud para etiquetarla a mano |
| `notebooks/explorar_ds015.ipynb` | Exploración inicial de los datos |
| `resultados/` | Tamaño final, líneas repetidas y documentos descontaminados |

`requirements.txt` fija `tokenizers==0.23.3`, la versión con la que se entrenó el tokenizador. La 1.x cambió la API (hay que llamar a `Tokenizer.compile()` antes de codificar), así que con ella fallan el `verify.py` de parametro-golfo y `filtrar_ds015.py`. Los tokens son los mismos: con la 1.0.1 y `compile()` salen idénticos, id a id, en los 36.989 documentos.

## Licencia de los datos

Wikisource se publica bajo CC BY-SA 4.0 y GFDL según la [fuente original](https://dumps.wikimedia.org/legal.html); la ficha de Hugging Face declara CC BY-SA 3.0. Este repositorio no incluye el dataset. Los CSV traen títulos y URL, y la muestra etiquetada y la revisión de líneas, fragmentos cortos de los textos, cada uno con su URL de Wikisource para la atribución.
