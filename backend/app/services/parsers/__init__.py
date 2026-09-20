from app.services.parsers.base import BaseParser
from app.services.parsers.lenta import parse_lenta
from app.services.parsers.rbc import parse_rbc
from app.services.parsers.ria import parse_ria
from app.services.parsers.kommersant import parse_kommersant
from app.services.parsers.aggregator import parse_all_sources

__all__ = [
    "BaseParser",
    "parse_lenta",
    "parse_rbc",
    "parse_ria",
    "parse_kommersant",
    "parse_all_sources",
]
