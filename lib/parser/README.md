# Flujo de ingesta

La carpeta `parser` transforma los archivos del corpus en objetos
`ParsedDocument`. El flujo actual es:

```text
raíz del corpus
    ↓
recorrer_archivos()
    ↓
detectar_parser()
    ↓
asignar doc_id (DOC-00001, DOC-00002, ...)
    ↓
parser.parse_seguro()
    ↓
cleaning.pipeline.limpiar_documento()
    ↓
(documento, error)
```

## Entrada

La raíz del corpus se pasa como argumento: `procesar_todo(raiz)`. El módulo no
procesa nada al importarse.

Desde el pipeline completo, la raíz llega con la opción `--corpus` del
`main.py` de la raíz del repositorio (por defecto `./docs`).

## Recorrido

`recorrer_archivos()` usa `os.walk()` y entrega cada `Path` mediante `yield`.
Ordena los subdirectorios y archivos en cada nivel, por lo que el recorrido es
reproducible sin cargar todas las rutas en memoria.

## Identificador

Los IDs se asignan con un único contador para todo el corpus, en el orden del
recorrido:

```text
DOC-00001
DOC-00002
DOC-00003
```

El contador aumenta cuando el archivo tiene un parser, incluso si su parseo
termina en error. Esto mantiene un identificador único para cada intento de
ingesta y evita reutilizar IDs dentro de una ejecución. Los archivos sin parser
no consumen ID.

## Selección y errores

Cada parser declara sus extensiones en `EXTENSIONES`. `detectar_parser()` las
consulta y devuelve una instancia del primer parser compatible. Una extensión
desconocida devuelve `None` y se omite.

`parse_seguro()` convierte fallos del parser en `ErrorParseo`; un archivo con
error no detiene el lote. La limpieza tiene el mismo aislamiento en `lib/parser/main.py`:
si `limpiar_documento()` falla, se genera otro `ErrorParseo` y se continúa.

## Limpieza

Cada documento válido pasa por `limpiar_documento()`, que normaliza texto,
elimina boilerplate, evalúa calidad, detecta idioma y calcula el hash.
`limpiar_corpus()` existe para la deduplicación entre documentos, pero todavía
no forma parte de `procesar_todo()`.

## Salida actual

`procesar_todo()` devuelve:

```python
(documentos_procesados, errores)
```

Si se le pasa `errores_salida`, además escribe los errores en ese archivo, un
JSON por línea. Si el corpus no produce ningún documento válido, lanza
`RuntimeError`.

Los `ParsedDocument` no necesitan serializarse a JSON para continuar: se pasan
directamente en memoria a la siguiente etapa, el `chunker`:

```text
documentos parseados y limpiados
    ↓
chunker
    ↓
chunks
```

Los errores sí se persisten (por defecto en `errores_parseo.jsonl`) para
conservar los archivos omitidos o fallidos y poder revisarlos después.
