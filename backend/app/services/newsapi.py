import asyncio
import logging
from datetime import datetime
from typing import Optional

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import AsyncSessionLocal
from app.models import Article, NewsSource, SentimentLabel
from app.services.sentiment import analyze_article_sentiment

logger = logging.getLogger(__name__)

NEWSAPI_URL = "https://newsapi.org/v2/everything"


async def fetch_news_archive(
    api_key: str,
    query: str = "бизнес OR политика OR технологии",
    language: str = "ru",
    from_date: str = "2026-08-15",
    page_size: int = 100,
    db_session: Optional[AsyncSession] = None,
) -> int:
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(
            NEWSAPI_URL,
            params={
                "apiKey": api_key,
                "q": query,
                "language": language,
                "from": from_date,
                "sortBy": "publishedAt",
                "pageSize": page_size,
            },
        )
        response.raise_for_status()
        data = response.json()

    if data.get("status") != "ok":
        logger.error(
            "NewsAPI error: %s - %s",
            data.get("code"),
            data.get("message"),
        )
        return 0

    articles_data = data.get("articles", [])
    if not articles_data:
        logger.info("No articles returned from NewsAPI")
        return 0

    session = db_session
    should_close = False
    if session is None:
        session = AsyncSessionLocal()
        should_close = True

    try:
        result = await session.execute(select(NewsSource))
        sources = result.scalars().all()
        source_map = {s.name.strip().lower(): s.id for s in sources}

        urls = [a["url"] for a in articles_data if a.get("url")]
        existing_urls = set()
        if urls:
            for i in range(0, len(urls), 100):
                batch = urls[i : i + 100]
                result = await session.execute(
                    select(Article.url).where(Article.url.in_(batch))
                )
                existing_urls.update(row[0] for row in result.all())

        new_articles = []
        for item in articles_data:
            url = item.get("url")
            if not url or url in existing_urls:
                continue

            source_name = (
                item.get("source", {}).get("name", "").strip().lower()
            )
            source_id = source_map.get(source_name)
            if source_id is None:
                logger.warning("Source not found in DB: %s", source_name)
                continue

            title = item.get("title", "")
            description = item.get("description", "")
            content = item.get("content", "")
            text = f"{title} {description} {content}"

            sentiment_score, sentiment_confidence = analyze_article_sentiment(text, language)
            if sentiment_score is None:
                sentiment_score = None
                sentiment_confidence = None
                sentiment_label = None
            else:
                if sentiment_score > 0.1:
                    sentiment_label = SentimentLabel.POSITIVE
                elif sentiment_score < -0.1:
                    sentiment_label = SentimentLabel.NEGATIVE
                else:
                    sentiment_label = SentimentLabel.NEUTRAL

            published_at_str = item.get("publishedAt")
            try:
                published_at = datetime.fromisoformat(
                    published_at_str.replace("Z", "+00:00")
                )
            except (ValueError, AttributeError):
                published_at = datetime.utcnow()

            article = Article(
                title=title,
                url=url,
                content=content or description or "",
                summary=description or "",
                image_url=item.get("urlToImage"),
                published_at=published_at,
                source_id=source_id,
                sentiment_score=sentiment_score,
                sentiment_label=sentiment_label,
                sentiment_confidence=sentiment_confidence,
            )
            new_articles.append(article)

        if new_articles:
            session.add_all(new_articles)
            await session.commit()
            logger.info("Saved %d new articles from NewsAPI", len(new_articles))

        return len(new_articles)
    except Exception:
        await session.rollback()
        raise
    finally:
        if should_close:
            await session.close()


async def run_newsapi_import(
    api_key: str,
    query: str = "бизнес OR политика OR технологии",
    from_date: str = "2026-08-15",
    page_size: int = 100,
) -> int:
    async with AsyncSessionLocal() as session:
        total = await fetch_news_archive(
            api_key=api_key,
            query=query,
            language="ru",
            from_date=from_date,
            page_size=page_size,
            db_session=session,
        )

    return total


if __name__ == "__main__":
    asyncio.run(run_newsapi_import(api_key="ТВОЙ_КЛЮЧ"))
