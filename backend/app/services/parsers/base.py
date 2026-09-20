from abc import ABC, abstractmethod
from typing import Any


class BaseParser(ABC):
    """Base class for all news source parsers.

    Each parser implements parse() which returns a list of dicts
    in the unified format:
    {
        "title": str,
        "link": str,
        "text": str,      # brief content / summary
        "date": datetime,
        "source": str,    # name of the media outlet
    }
    """

    @property
    @abstractmethod
    def source_name(self) -> str:
        """Name of the media outlet (e.g. 'Lenta.ru')."""
        pass

    @abstractmethod
    async def parse(self) -> list[dict[str, Any]]:
        """Fetch and parse news from the source.

        Returns a list of news dicts in the unified format.
        Must be wrapped in try-except by the caller or aggregator.
        """
        pass
