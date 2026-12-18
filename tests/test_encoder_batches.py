"""Armado de batches por casillas y envio de cada batch completo al modelo."""

from __future__ import annotations

from docuengine.chunker.models import Chunk
from docuengine.encoder.enc import generar_batches, vectorizar


def chunk_con_tokens(id_: int, num_tokens: int) -> Chunk:
    """Un Chunk minimo; para armar batches solo importan id_ y num_tokens."""
    return Chunk(
        id_=id_,
        chunk_id=f"doc-a-chunk-{id_:04d}",
        doc_id="doc-a",
        indice=id_,
        num_tokens=num_tokens,
        texto=f"contenido del chunk {id_}",
        fuente="doc-a.pdf",
        formato="pdf",
    )


def tokens_por_batch(batches: list[list[Chunk]]) -> list[list[int]]:
    return [[chunk.num_tokens for chunk in batch] for batch in batches]


def casillas(batch: list[Chunk]) -> int:
    """Tamano de la tabla que procesa el modelo: filas x la fila mas larga."""
    return len(batch) * max(chunk.num_tokens for chunk in batch)


def test_agrupa_por_casillas_y_no_por_cantidad_de_chunks():
    """El 300 no entra con los cuatro primeros: 5 x 300 = 1500 > 1000.

    Sumados darian 950 y cabrian, pero el relleno iguala todas las filas a la
    mas larga, asi que la cuenta es multiplicar, no sumar.
    """
    largos = [100, 100, 200, 250, 300, 600, 1200]
    chunks = [chunk_con_tokens(i, n) for i, n in enumerate(largos)]

    batches = generar_batches(chunks, max_casillas=1000)

    assert tokens_por_batch(batches) == [[100, 100, 200, 250], [300], [600], [1200]]


def test_el_limite_exacto_cabe():
    chunks = [chunk_con_tokens(i, 250) for i in range(4)]

    batches = generar_batches(chunks, max_casillas=1000)

    assert tokens_por_batch(batches) == [[250, 250, 250, 250]]


def test_ordena_antes_de_agrupar():
    """Sin ordenar saldrian [5, 50] y [6, 48], con mucho relleno."""
    largos = [5, 50, 6, 48]
    chunks = [chunk_con_tokens(i, n) for i, n in enumerate(largos)]

    batches = generar_batches(chunks, max_casillas=100)

    assert tokens_por_batch(batches) == [[5, 6], [48, 50]]


def test_un_chunk_que_solo_ya_se_pasa_va_solo_y_no_deja_batches_vacios():
    chunks = [chunk_con_tokens(0, 1200), chunk_con_tokens(1, 1500)]

    batches = generar_batches(chunks, max_casillas=1000)

    assert tokens_por_batch(batches) == [[1200], [1500]]
    assert all(len(batch) > 0 for batch in batches)


def test_ningun_batch_de_varios_chunks_se_pasa_del_limite():
    largos = [7, 300, 12, 45, 45, 180, 90, 260, 3, 120, 75, 210, 33, 150]
    chunks = [chunk_con_tokens(i, n) for i, n in enumerate(largos)]

    batches = generar_batches(chunks, max_casillas=600)

    for batch in batches:
        if len(batch) > 1:
            assert casillas(batch) <= 600


def test_no_pierde_ni_repite_chunks():
    largos = [7, 300, 12, 45, 45, 180, 90, 260, 3, 120, 75, 210, 33, 150, 2000]
    chunks = [chunk_con_tokens(i, n) for i, n in enumerate(largos)]

    batches = generar_batches(chunks, max_casillas=600)

    ids = sorted(chunk.id_ for batch in batches for chunk in batch)
    assert ids == list(range(len(largos)))


def test_sin_chunks_no_hay_batches():
    assert generar_batches([], max_casillas=1000) == []


class ModeloFalso:
    """Imita encode(): anota con que se le llamo y devuelve vectores de juguete."""

    def __init__(self) -> None:
        self.llamadas: list[tuple[list[str], int]] = []

    def encode(self, textos: list[str], batch_size: int = 32):
        self.llamadas.append((list(textos), batch_size))
        return [[1.0, 0.0] for _ in textos]


def test_vectorizar_manda_el_batch_completo_en_una_sola_llamada():
    """Sin batch_size=len(textos), encode volveria a partir el batch de a 32.

    Y si encode no aceptara batch_size, el except reintentaria chunk por chunk
    sin avisar: aqui eso se veria como una llamada por chunk.
    """
    batch = [chunk_con_tokens(i, 10) for i in range(50)]
    modelo = ModeloFalso()

    buenos, malos = vectorizar(batch, modelo)

    assert len(modelo.llamadas) == 1
    textos, batch_size = modelo.llamadas[0]
    assert len(textos) == 50
    assert batch_size == 50
    assert len(buenos) == 50
    assert malos == []
