import logging
from datetime import datetime
from typing import Any

from app.services.parsers.lenta import parse_lenta
from app.services.parsers.rbc import parse_rbc
from app.services.parsers.ria import parse_ria
from app.services.parsers.kommersant import parse_kommersant

logger = logging.getLogger(__name__)

# All registered parser functions
PARSERS = [
    parse_lenta,
    parse_rbc,
    parse_ria,
    parse_kommersant,
]


async def parse_all_sources() -> list[dict[str, Any]]:
    """Run all news source parsers with error isolation and deduplication.

    Each parser is wrapped in its own try-except block so that if one source
    fails (e.g. RBC changes its layout), the others continue unaffected.

    Deduplication is performed by link — if a URL was already collected from
    another source, it is skipped.

    Returns:
        List of unique news dicts in unified format:
        {title, link, text, date, source}
    """
    seen_links: set[str] = set()
    all_articles: list[dict[str, Any]] = []

    for parser_fn in PARSERS:
        source_name = parser_fn.__name__
        try:
            articles = await parser_fn()
        except Exception as e:
            # If a parser itself raises an unexpected error (should not happen
            # since each is internally wrapped, but safety net), log and continue.
            logger.error(f"Aggregator: {source_name} raised unexpected error: {e}")
            continue

        added_count = 0
        for article in articles:
            link = article.get("link", "").strip()

            # Deduplicate by link within the current session
            if link in seen_links:
                continue

            # Validate required fields before adding
            if not article.get("title") or not article.get("link"):
                continue

            seen_links.add(link)
            all_articles.append(article)
            added_count += 1

        logger.info(
            f"Aggregator: {source_name} added {added_count} new articles "
            f"(total so far: {len(all_articles)})"
        )

    # Sort by date descending (newest first)
    all_articles.sort(key=lambda a: a.get("date") or datetime.min, reverse=True)

    logger.info(f"Aggregator: collected {len(all_articles)} unique articles total")
    return all_articles
