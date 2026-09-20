import feedparser
import logging
from datetime import datetime
from typing import Any

import httpx
from bs4 import BeautifulSoup

from app.services.parsers.base import BaseParser

logger = logging.getLogger(__name__)

RSS_URL = "https://lenta.ru/rss/top7"


async def parse_lenta() -> list[dict[str, Any]]:
    """Parse Lenta.ru news via RSS feed.

    Preserves the original Lenta.ru parsing logic (feedparser-based)
    and outputs unified dicts: {title, link, text, date, source}.
    """
    articles: list[dict[str, Any]] = []

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(RSS_URL)
            response.raise_for_status()
            feed = feedparser.parse(response.text)

        for entry in feed.entries[:50]:
            try:
                title = entry.get("title", "").strip()
                link = entry.get("link", "").strip()
                summary = entry.get("summary", "")
                content = _extract_content(entry)

                # text = brief summary: use summary or content if available
                text = summary or content or ""

                published_at = _parse_date(entry)

                if title and link:
                    articles.append(
                        {
                            "title": title,
                            "link": link,
                            "text": text,
                            "date": published_at,
                            "source": "Lenta.ru Main",
                        }
                    )
            except Exception as e:
                logger.warning(f"Lenta.ru: error parsing entry: {e}")
                continue

    except Exception as e:
        logger.error(f"Lenta.ru parser error: {e}")
        return []

    logger.info(f"Lenta.ru: parsed {len(articles)} articles")
    return articles


def _parse_date(entry) -> datetime:
    """Extract publication date from feedparser entry."""
    for field in ["published_parsed", "updated_parsed"]:
        if hasattr(entry, field) and getattr(entry, field):
            try:
                return datetime(*getattr(entry, field)[:6])
            except Exception:
                pass
    return datetime.utcnow()


def _extract_content(entry) -> str:
    """Extract full content from feedparser entry."""
    if "content" in entry and entry.content:
        return entry.content[0].value
    return entry.get("summary", "")
