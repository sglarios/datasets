# Catálogo de basura · DS-015 Wikimedia Wikisource (volcado 20231201)

Lo que vamos encontrando al explorar el dataset y qué hacemos con cada cosa. Acabará resumido en la columna `tratamiento_aplicado` del registro.

| # | Tipo | Ejemplo | Alcance | Decisión |
|---|---|---|---|---|
| 1 | Etiquetas HTML | `<div style='text-align:justify'>`, `<poem>`, `<center>` | ~10.000 docs (casi 1 de cada 4). Casi nunca se cierran (8.786 `<div style…>` frente a 398 `</div>`) | Quitar solo la etiqueta y conservar el texto. `<br>` → salto de línea |
| 2 | Plantillas wiki | `{{Encabezado \|título=… \|autor=… }}` | 105 docs | Quitar la plantilla |
| 3 | Teatro con tablas wiki y sin diálogos | `\|colspan=2\|Salen LIDORA y CLODIO`, "Vase"… | ~125 docs con `colspan` (comedias del Siglo de Oro), ~200 con marcado de tabla en total | Quitar el documento entero: solo quedan las acotaciones, los versos se perdieron al crear el dataset. Anotarlo como limitación |
| 4 | Enlaces interwiki | `sr:Говор на Газиместану` | por medir | Quitar la línea. Revisar falsos positivos |
| 5 | Líneas de navegación repetidas | "Poesías", "ES-E", "Diccionario de Arquitectura Civil" | 427 líneas distintas que salen en ≥ 50 docs | Quitar, revisando la lista a mano: también salen "I", "II" o "Ella dijo:", que son contenido |
| 6 | Índices de boletines | `Diario Oficial de El Salvador/Tomo 42/Número 107`: solo encabezados de sección o listas de enlaces a otros números | 209 de los 891 docs de boletines (Diario Oficial y Gaceta de El Salvador, Registro Nacional argentino…) | Quitar los boletines con longitud media de línea < 40 caracteres. Solo se aplica a boletines: en el resto la regla se llevaría poemas. El resto de boletines (decretos y actas del siglo XIX) se queda: es texto jurídico, del mismo tipo que los boletines del examen |
| 7 | Duplicados exactos | | 59 textos repetidos, 168 copias sobrantes, ~182.000 caracteres. Mediana: 186 caracteres | La mayoría no son copias de una obra, sino **páginas vacías** de obras distintas que solo conservan la navegación (las Gacelas y Casidas de Lorca, los Episodios Nacionales de Galdós). Los pocos duplicados largos (> 1.000 caracteres, unos 11) son capítulos repetidos en dos páginas. Propuesta: deduplicar dejando una copia; las carcasas cortas ya caen con la limpieza (#5) y el umbral |
| 8 | Páginas `<pages …>` sin contenido | `Kresala/Garizumako egunetan`: solo la etiqueta con autor, libro escaneado y páginas | 152 docs, 151 de ellos en euskera (el 16 % de los docs en eu). Mediana de 14 caracteres fuera de la etiqueta | El texto vive en las páginas escaneadas del libro y no se incluyó. Quitar la etiqueta; el umbral se lleva las carcasas. Excepción que se conserva sola: *Gero* (Axular), 569.000 caracteres con contenido |
| 9 | OCR roto | `ren-\ndir`, `co-\nmo` (palabras partidas a final de línea) | Raro: Wikisource lo corrigen personas a mano. Las palabras partidas se concentran en unos pocos docs copiados de periódicos y gacetas | Unir las palabras partidas por guion a final de línea. No hace falta filtrar documentos por OCR |

## Decisiones finales (30.12.2026)

- Descontaminación: fuera los documentos que comparten algún 13-grama con el examen BPB v1.2 (mismo cálculo que `check_bpb_contamination.py` y mismo criterio que parametro-golfo-train): 85 docs (53 es, 26 ca, 5 gl, 1 eu), casi todos leyes y decretos modernos que comparten fórmulas jurídicas con los boletines del examen.
- Umbral: 200 caracteres sobre el texto limpio. En una muestra a mano de 50 docs entre 100 y 200 caracteres, solo 3 tenían valor.
- Líneas repetidas: se conservan 142 (numeración, encabezados, diálogos, fórmulas jurídicas, firmas) y se quitan 257.
- Resultado: 36.989 docs, 387,5 M caracteres, ~105,5 M tokens con spanislm-16k-baseline (es 96,2 M · ca 2,5 M · gl 1,7 M · eu 5,1 M).

## Hallazgos que no son basura

- Los títulos con paréntesis no son basura: `(Rubén Darío)`, `(Machado)` distinguen poemas por autor. Sí lo son las entradas de diccionario `(DAC)`, `(DEIE)`… cuando, tras quitar su línea de pie repetida, se quedan en casi nada.
- Entre 300 y 500 caracteres hay poemas cortos de calidad ("Árboles", 1919; cancioneros; poesía en euskera). Por eso el umbral de longitud se decide al final, sobre el texto ya limpio.
- Un filtro por "líneas que empiezan por `!`" (cabecera de tabla wiki) cazaba una carta de 1809 con exclamaciones escritas sin `¡`. Siempre mirar ejemplos de lo que caza cada filtro.

## Datos personales

Los boletines son registros oficiales públicos de hace más de cien años, con nombres de personas ya fallecidas (por ejemplo, un decreto que concede dinero a "las viudas hijas del finado General don Santiago Delgado"). Se mantiene `datos_personales = posible`, con esa justificación.

## Pendiente

- Decidir el umbral de longitud sobre el texto limpio (mirar % de texto, no solo de documentos).
- Contar tokens con el tokenizador oficial después del filtrado.
