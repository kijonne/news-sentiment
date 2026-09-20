import feedparser
import logging
from datetime import datetime
from typing import Any

import httpx
from bs4 import BeautifulSoup

from app.services.parsers.base import BaseParser

logger = logging.getLogger(__name__)

RSS_URL = "https://ria.ru/export/rss2/index.xml"
HTML_URL = "https://ria.ru/"


async def parse_ria() -> list[dict[str, Any]]:
    """Parse RIA Novosti news.

    Attempts RSS feed first; falls back to HTML parsing if RSS is unavailable.
    Outputs unified dicts: {title, link, text, date, source}.
    """
    articles: list[dict[str, Any]] = []

    try:
        articles = await _parse_rss()
        if articles:
            logger.info(f"RIA: parsed {len(articles)} articles via RSS")
            return articles
    except Exception as e:
        logger.warning(f"RIA RSS parsing failed, trying HTML: {e}")

    try:
        articles = await _parse_html()
        logger.info(f"RIA: parsed {len(articles)} articles via HTML")
        return articles
    except Exception as e:
        logger.error(f"RIA HTML parsing also failed: {e}")
        return []


async def _parse_rss() -> list[dict[str, Any]]:
    """Parse RIA Novosti via RSS feed."""
    articles: list[dict[str, Any]] = []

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

            text = summary or content or ""
            published_at = _parse_date(entry)

            if title and link:
                articles.append(
                    {
                        "title": title,
                        "link": link,
                        "text": text,
                        "date": published_at,
                        "source": "RIA Novosti",
                    }
                )
        except Exception as e:
            logger.warning(f"RIA RSS: error parsing entry: {e}")
            continue

    return articles


async def _parse_html() -> list[dict[str, Any]]:
    """Fallback: parse RIA Novosti main page for article links via HTML."""
    articles: list[dict[str, Any]] = []

    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(HTML_URL)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")

    for link_tag in soup.find_all("a", href=True)[:50]:
        href = link_tag["href"]
        if not href.startswith("http"):
            href = str(httpx.URL(HTML_URL).join(href))

        title = link_tag.get_text(strip=True)
        if len(title) < 10 or not href.startswith("https://ria.ru/"):
            continue

        articles.append(
            {
                "title": title,
                "link": href,
                "text": "",
                "date": datetime.utcnow(),
                "source": "RIA Novosti",
            }
        )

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
