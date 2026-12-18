"""Mide que tan bien recupera DocuEngine, comparando contra respuestas conocidas.

Cada consulta de evaluacion lleva, ademas de `query_id` y `text`, la clave
`esperado`: el nombre exacto del archivo (o una lista de nombres) que deberia
salir para esa pregunta. generador.py ignora esa clave, asi que el mismo
archivo sirve para generar los resultados y para evaluarlos:

    {"query_id": "q001", "text": "¿que es un embedding?", "esperado": "Embedings.md"}

Uso:
    python scripts/generador.py --consultas data/consultas.jsonl
    python scripts/evaluar.py --consultas data/consultas.jsonl

Metricas:
    Recall@k  fraccion de preguntas en las que un resultado del archivo esperado
              aparece entre los primeros k.
    MRR       promedio de 1/posicion del primer acierto (0 si no aparece).
              Premia que el acierto salga mas arriba, no solo que salga.

Se mide a nivel de archivo: un fragmento cuenta como acierto si viene del
archivo esperado. Es menos exigente que marcar el fragmento exacto, pero no
depende de como se corten los chunks, asi que las preguntas siguen sirviendo
si cambia el chunker.
"""

from __future__ import annotations

import argparse
import json
import unicodedata
from pathlib import Path

CORTES_DOCUMENTOS = (1, 3)
CORTES_FRAGMENTOS = (1, 3, 10)


def nfc(texto: str) -> str:
    """macOS puede guardar los nombres con tildes en otra forma Unicode (NFD)."""
    return unicodedata.normalize("NFC", texto)


def leer_jsonl(ruta: Path) -> list[dict]:
    with open(ruta, encoding="utf-8") as archivo:
        return [json.loads(linea) for linea in archivo if linea.strip()]


def mapa_doc_a_fuente(base: Path) -> dict[str, str]:
    """doc_id -> nombre del archivo original, leido de la metadata del indice."""
    mapa: dict[str, str] = {}
    for metadata in sorted(base.glob("encoder_*/metadata.jsonl")):
        for registro in leer_jsonl(metadata):
            mapa.setdefault(registro["doc_id"], nfc(registro["metadata"]["fuente"]))
    if not mapa:
        raise FileNotFoundError(f"No hay metadata.jsonl dentro de {base}/encoder_*/")
    return mapa


def posicion_del_acierto(doc_ids: list[str], esperados: set[str], fuentes: dict[str, str]) -> int | None:
    """Posicion (desde 1) del primer resultado que viene de un archivo esperado."""
    for posicion, doc_id in enumerate(doc_ids, start=1):
        if fuentes.get(doc_id) in esperados:
            return posicion
    return None


def recall(posiciones: list[int | None], k: int) -> float:
    return sum(1 for p in posiciones if p is not None and p <= k) / len(posiciones)


def mrr(posiciones: list[int | None]) -> float:
    return sum(1 / p for p in posiciones if p is not None) / len(posiciones)


def evaluar(consultas: list[dict], resultados: list[dict], fuentes: dict[str, str]) -> dict:
    por_id = {r["query_id"]: r for r in resultados}
    filas = []
    for consulta in consultas:
        esperado = consulta.get("esperado")
        if esperado is None:
            continue
        esperados = {nfc(e) for e in ([esperado] if isinstance(esperado, str) else esperado)}
        resultado = por_id.get(consulta["query_id"])
        if resultado is None:
            raise ValueError(f"{consulta['query_id']} no esta en los resultados; corre generador.py otra vez")

        docs = [d["doc_id"] for d in sorted(resultado["documents"], key=lambda d: int(d["rank"]))]
        frags = [f["doc_id"] for f in sorted(resultado["fragments"], key=lambda f: int(f["rank"]))]
        filas.append({
            "query_id": consulta["query_id"],
            "texto": consulta["text"],
            "esperado": ", ".join(sorted(esperados)),
            "pos_documento": posicion_del_acierto(docs, esperados, fuentes),
            "pos_fragmento": posicion_del_acierto(frags, esperados, fuentes),
            "primer_documento": fuentes.get(docs[0], "?") if docs else "-",
        })

    if not filas:
        raise ValueError("Ninguna consulta tiene la clave 'esperado'; no hay nada que medir")

    pos_docs = [f["pos_documento"] for f in filas]
    pos_frags = [f["pos_fragmento"] for f in filas]
    return {
        "filas": filas,
        "documentos": {f"Recall@{k}": recall(pos_docs, k) for k in CORTES_DOCUMENTOS} | {"MRR": mrr(pos_docs)},
        "fragmentos": {f"Recall@{k}": recall(pos_frags, k) for k in CORTES_FRAGMENTOS} | {"MRR": mrr(pos_frags)},
    }


def imprimir(informe: dict, sin_esperado: int) -> None:
    def pos(p: int | None) -> str:
        return str(p) if p is not None else "—"

    print(f"{'id':<6}{'doc':>5}{'frag':>6}  pregunta → esperado (salio 1.º)")
    for fila in informe["filas"]:
        print(
            f"{fila['query_id']:<6}{pos(fila['pos_documento']):>5}{pos(fila['pos_fragmento']):>6}  "
            f"{fila['texto']} → {fila['esperado']} ({fila['primer_documento']})"
        )
    print(f"\n{len(informe['filas'])} preguntas evaluadas", end="")
    print(f", {sin_esperado} sin 'esperado' (ignoradas)" if sin_esperado else "")
    for nivel in ("documentos", "fragmentos"):
        metricas = "   ".join(f"{nombre} {valor:.0%}" if nombre != "MRR" else f"MRR {valor:.2f}"
                               for nombre, valor in informe[nivel].items())
        print(f"{nivel:<11} {metricas}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Evalua resultados.jsonl contra respuestas conocidas.")
    parser.add_argument("--consultas", type=Path, required=True,
                        help="JSONL de consultas con la clave 'esperado'")
    parser.add_argument("--resultados", type=Path, default=Path("./data/salidas/resultados.jsonl"))
    parser.add_argument("--base", type=Path, default=Path("./data/salidas/base_vectorial"))
    args = parser.parse_args(argv)

    consultas = leer_jsonl(args.consultas)
    informe = evaluar(consultas, leer_jsonl(args.resultados), mapa_doc_a_fuente(args.base))
    imprimir(informe, sum(1 for c in consultas if "esperado" not in c))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
