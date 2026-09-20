"""Standalone RSS feed parser for multiple Russian news sources.

Iterates over RSS_SOURCES, fetches each feed with shared headers,
parses XML via feedparser, and prints article titles/links.
Each request is isolated in try-except so one failure doesn't stop the loop.
"""

import feedparser
import requests

# --- Shared settings applied to ALL requests ---
HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; MyNewsBot/1.0; +http://mynewssite.ru)"
}

# --- RSS sources to parse (add new URLs here) ---
RSS_SOURCES = [
    "https://rssexport.rbc.ru/rbcnews/news/20/full.rss",       # РБК
    "https://lenta.ru/rss/top7",                                # Лента
    "https://ria.ru/export_rss2_archive_index.xml",             # РИА Новости
    "https://www.kommersant.ru/RSS/news.xml",                   # Коммерсантъ
]


def parse_feed(url: str) -> list[dict]:
    """Fetch and parse a single RSS feed.

    Args:
        url: RSS feed URL.

    Returns:
        List of article dicts with title and link.
    """
    # Request with shared headers — wrapped in try-except for safety
    try:
        response = requests.get(url, headers=HEADERS, timeout=30)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        print(f"[ERROR] Failed to fetch {url}: {e}")
        return []

    # Parse XML structure with feedparser
    feed = feedparser.parse(response.text)

    articles = []
    for entry in feed.entries:
        title = entry.get("title", "").strip()
        link = entry.get("link", "").strip()
        if title and link:
            articles.append({"title": title, "link": link})

    return articles


def main() -> None:
    """Iterate over all RSS sources and print parsed articles."""
    for url in RSS_SOURCES:
        print(f"\n--- Parsing: {url} ---")
        articles = parse_feed(url)

        if not articles:
            print(f"  No articles found (or feed was unreachable).")
            continue

        for i, article in enumerate(articles, start=1):
            print(f"  {i}. {article['title']}")
            print(f"     {article['link']}")


if __name__ == "__main__":
    main()
