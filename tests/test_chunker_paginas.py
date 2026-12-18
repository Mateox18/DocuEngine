"""Cada chunk guarda la pagina y el tipo del bloque donde empieza su texto.

Antes los tomaba del primer bloque de la seccion, el mismo para todos sus chunks.
"""

from __future__ import annotations

from docuengine.chunker.fragmentador import fragmentar_documento
from docuengine.parser.models import Block, ParsedDocument

SECCION = ["Capitulo 2: El agua"]


def parrafo(texto: str, pagina: int | None) -> Block:
    ancla = {"pagina": pagina} if pagina is not None else {}
    return Block(tipo="paragraph", texto=texto, ancla=ancla, seccion_path=SECCION)


def documento(*bloques: Block) -> ParsedDocument:
    return ParsedDocument(
        doc_id="DOC-00001",
        fuente="manual.pdf",
        formato="pdf",
        ruta_original="manual.pdf",
        blocks=list(bloques),
    )


def seccion_de_tres_paginas() -> ParsedDocument:
    """Oraciones de 6 y 5 palabras (pag. 5), 4 y 5 (pag. 6) y 4 (pag. 7)."""
    return documento(
        parrafo("El agua hierve a 100 grados. A esa temperatura se evapora.", 5),
        parrafo("Las plantas necesitan agua. La absorben por la raiz.", 6),
        parrafo("El suelo guarda humedad.", 7),
    )


def test_cada_chunk_toma_la_pagina_de_su_primera_oracion():
    """Antes los tres salian con la pagina 5, la del primer bloque de la seccion."""
    chunks = fragmentar_documento(seccion_de_tres_paginas(), lim=10, over=0)

    assert [c.texto for c in chunks] == [
        "El agua hierve a 100 grados.",
        "A esa temperatura se evapora. Las plantas necesitan agua.",
        "La absorben por la raiz. El suelo guarda humedad.",
    ]
    assert [c.pagina for c in chunks] == [5, 5, 6]


def test_con_traslape_la_pagina_es_la_de_la_oracion_repetida():
    """El grupo nuevo arranca con la ultima oracion del anterior, y con su pagina."""
    chunks = fragmentar_documento(seccion_de_tres_paginas(), lim=10, over=1)

    assert [c.texto for c in chunks] == [
        "El agua hierve a 100 grados.",
        "El agua hierve a 100 grados. A esa temperatura se evapora.",
        "A esa temperatura se evapora. Las plantas necesitan agua.",
        "Las plantas necesitan agua. La absorben por la raiz.",
        "La absorben por la raiz. El suelo guarda humedad.",
    ]
    assert [c.pagina for c in chunks] == [5, 5, 5, 6, 6]


def test_los_pedazos_de_una_oracion_gigante_conservan_su_pagina():
    """Sin puntuacion (tipico de OCR) la oracion supera el limite y se parte."""
    gigante = " ".join(f"palabra{i}" for i in range(25))
    chunks = fragmentar_documento(
        documento(parrafo("Inicio corto.", 8), parrafo(gigante, 9)), lim=10, over=0
    )

    assert [len(c.texto.split()) for c in chunks] == [2, 10, 10, 5]
    assert [c.pagina for c in chunks] == [8, 9, 9, 9]


def test_cada_chunk_toma_el_tipo_del_bloque_de_su_primera_oracion():
    """Una seccion que empieza con un parrafo y sigue con una lista."""
    lista = Block(
        tipo="list_item",
        texto="Hervir el agua antes de beberla.",
        ancla={"pagina": 4},
        seccion_path=SECCION,
    )
    doc = documento(
        parrafo("El agua hierve a 100 grados. A esa temperatura se evapora.", 3), lista
    )

    chunks = fragmentar_documento(doc, lim=10, over=0)

    assert [c.tipo_bloque_origen for c in chunks] == ["paragraph", "paragraph", "list_item"]
    assert [c.pagina for c in chunks] == [3, 3, 4]


def test_sin_pagina_en_el_ancla_el_chunk_queda_sin_pagina():
    """Markdown, CSV o HTML no tienen paginas: el chunk debe quedar en None."""
    chunks = fragmentar_documento(documento(parrafo("Texto sin paginas.", None)), lim=10, over=0)

    assert [c.pagina for c in chunks] == [None]
