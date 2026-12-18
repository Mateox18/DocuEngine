"""Capa comun de limpieza posterior al parseo.

Deliberadamente sin imports: algunas funciones cargan dependencias opcionales
como ftfy o langdetect, y no queremos forzarlas al importar `docuengine.parser.cleaning`.
"""

from docuengine.parser.cleaning.dedup import calcular_hash, deduplicar_documentos
from docuengine.parser.cleaning.dehyphen import unir_palabras_cortadas

__all__ = ["calcular_hash", "deduplicar_documentos", "unir_palabras_cortadas"]
