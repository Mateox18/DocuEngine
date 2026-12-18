import logging
from pathlib import Path

from docuengine.parser.parsers.html_parser import HtmlParser
from docuengine.parser.parsers.base import BaseParser
from docuengine.parser.parsers.json_parser import JsonParser
from docuengine.parser.parsers.pdf_parser import PdfParser
from docuengine.parser.parsers.pbf_parser import PbfParser
from docuengine.parser.parsers.image_parser import ImageParser
from docuengine.parser.parsers.tabular_parser import TabularParser
from docuengine.parser.parsers.text_parser import TextParser

logger = logging.getLogger(__name__)

PARSERS = [
    TextParser,
    HtmlParser,
    JsonParser,
    PdfParser,
    TabularParser,
    ImageParser,
    PbfParser,
]

def detectar_parser(archivo: Path) -> BaseParser | None:
    """Busca un parser sin detener el procesamiento del lote."""
    for parser_cls in PARSERS:
        if parser_cls.puede_parsear(archivo):
            return parser_cls()

    logger.warning(
        "Archivo omitido: formato no soportado: %s",
        archivo,
    )
    return None

