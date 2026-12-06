import asyncio
import logging
from datetime import datetime
from typing import Optional
import feedparser
from bs4 import BeautifulSoup
import httpx
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models import Article, NewsSource, SentimentLabel, ScrapingLog, SentimentAnalysis
from app.services.parsers.aggregator import parse_all_sources
from app.services.sentiment import analyze_title
from app.services.classifier import classify
from app.services.anomaly_detector import check_anomalies
from app.websocket import manager
from app.validation import is_valid_http_url

logger = logging.getLogger(__name__)
settings = get_settings()

_LABEL_TO_ENUM = {
    "Положительный": SentimentLabel.POSITIVE,
    "Негативный": SentimentLabel.NEGATIVE,
    "Нейтральный": SentimentLabel.NEUTRAL,
}


def _resolve_sentiment_label(rubert_label: str) -> Optional[SentimentLabel]:
    """Преобразует строку от rubert-tiny2 в enum SentimentLabel."""
    return _LABEL_TO_ENUM.get(rubert_label)


async def _save_sentiment_analysis(
    db: AsyncSession,
    article_id: int | None,
    user_article_id: int | None,
    model_name: str,
    model_version: str,
    sentiment_score: float,
    sentiment_label: SentimentLabel,
    confidence: float | None,
):
    """Сохраняет результат анализа тональности в таблицу sentiment_analysis."""
    # Mark previous analyses as not current (avoid duplicate "current" rows)
    if article_id:
        await db.execute(
            update(SentimentAnalysis)
            .where(
                SentimentAnalysis.article_id == article_id,
                SentimentAnalysis.is_current.is_(True),
            )
            .values(is_current=False)
        )
    elif user_article_id:
        await db.execute(
            update(SentimentAnalysis)
            .where(
                SentimentAnalysis.user_article_id == user_article_id,
                SentimentAnalysis.is_current.is_(True),
            )
            .values(is_current=False)
        )

    analysis = SentimentAnalysis(
        article_id=article_id,
        user_article_id=user_article_id,
        model_name=model_name,
        model_version=model_version,
        sentiment_score=sentiment_score,
        sentiment_label=sentiment_label,
        confidence=confidence,
        is_current=True,
    )
    db.add(analysis)
    # Flush, чтобы последующий вызов (для этого же объекта) увидел запись
    # в БД и корректно снял is_current с предыдущей.
    await db.flush()


class ScraperService:
    def __init__(self):
        self.is_running = False
        self.last_run: Optional[datetime] = None
        self.last_run_status: Optional[str] = None
        self.articles_scraped = 0
        self.articles_processed = 0
        self.errors: list[str] = []
        self._category_map: dict[str, int] = {}

    async def _load_category_map(self, db: AsyncSession) -> None:
        """Загружает соответствие slug категории -> id из справочника."""
        from app.models import Category

        result = await db.execute(select(Category))
        self._category_map = {c.slug: c.id for c in result.scalars().all()}

    async def _classify_article(
        self, title: str, summary: str = "", content: str = ""
    ) -> Optional[int]:
        """Возвращает category_id или None, если категорию не удалось определить."""
        slug = classify(title, summary, content)
        if not slug:
            return None
        return self._category_map.get(slug)

    async def _save_article(
        self,
        db: AsyncSession,
        data: dict,
        source_id: int,
        sentiment_score,
        sentiment_label,
        sentiment_confidence,
        published_at,
    ) -> Optional[int]:
        """Создаёт статью с определённой категорией и возвращает её id."""
        category_id = await self._classify_article(
            data.get("title", ""),
            data.get("summary", ""),
            data.get("content", ""),
        )

        new_article = Article(
            title=data["title"],
            url=data["url"],
            content=data.get("content"),
            summary=data.get("summary"),
            image_url=data.get("image_url"),
            published_at=published_at,
            source_id=source_id,
            category_id=category_id,
            sentiment_score=sentiment_score,
            sentiment_label=sentiment_label,
            sentiment_confidence=sentiment_confidence,
        )
        db.add(new_article)
        await db.flush()

        # Save sentiment analysis
        if sentiment_score is not None and sentiment_label is not None:
            await _save_sentiment_analysis(
                db=db,
                article_id=new_article.id,
                user_article_id=None,
                model_name=settings.SENTIMENT_CLASSIFIER,
                model_version="1.0",
                sentiment_score=sentiment_score,
                sentiment_label=sentiment_label,
                confidence=sentiment_confidence,
            )

        await db.commit()
        return new_article.id

    async def fetch_rss(self, source: NewsSource) -> list[dict]:
        if not source.rss_url:
            return []

        try:
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                response = await client.get(source.rss_url)
                response.raise_for_status()
                feed = feedparser.parse(response.text)

            articles = []
            for entry in feed.entries[:50]:
                article_data = {
                    "title": entry.get("title", "").strip(),
                    "url": entry.get("link", "").strip(),
                    "published_at": self._parse_date(entry),
                    "summary": entry.get("summary", ""),
                    "content": self._extract_content(entry),
                    "image_url": self._extract_image(entry),
                }
                if article_data["title"] and is_valid_http_url(article_data["url"]):
                    articles.append(article_data)
            return articles
        except Exception as e:
            logger.error(f"Error fetching RSS from {source.name}: {e}")
            self.errors.append(f"{source.name}: {str(e)}")
            return []

    async def fetch_html(self, source: NewsSource) -> list[dict]:
        try:
            async with httpx.AsyncClient(timeout=30.0, follow_redirects=True) as client:
                response = await client.get(source.url)
                response.raise_for_status()
                soup = BeautifulSoup(response.text, "html.parser")

            articles = []
            for link in soup.find_all("a", href=True)[:50]:
                href = link["href"]
                if not href.startswith("http"):
                    href = httpx.URL(source.url).join(href).human_repr()

                title = link.get_text(strip=True)
                if len(title) < 10:
                    continue
                if not is_valid_http_url(href):
                    continue

                articles.append(
                    {
                        "title": title,
                        "url": href,
                        "published_at": datetime.utcnow(),
                        "summary": "",
                        "content": "",
                        "image_url": None,
                    }
                )
            return articles
        except Exception as e:
            logger.error(f"Error fetching HTML from {source.name}: {e}")
            self.errors.append(f"{source.name}: {str(e)}")
            return []

    def _parse_date(self, entry) -> datetime:
        for field in ["published_parsed", "updated_parsed"]:
            if hasattr(entry, field) and getattr(entry, field):
                try:
                    return datetime(*getattr(entry, field)[:6])
                except Exception:
                    pass
        return datetime.utcnow()

    def _extract_content(self, entry) -> str:
        if "content" in entry and entry.content:
            return entry.content[0].value
        return entry.get("summary", "")

    def _extract_image(self, entry) -> Optional[str]:
        if "media_content" in entry:
            for media in entry.media_content:
                if media.get("type", "").startswith("image/"):
                    return media.get("url")
        if "links" in entry:
            for link in entry.links:
                if link.get("type", "").startswith("image/"):
                    return link.get("href")
        return None

    async def scrape_source(self, db: AsyncSession, source: NewsSource) -> int:
        # Create scraping log entry
        scraping_log = ScrapingLog(
            source_id=source.id,
            status="running",
            started_at=datetime.utcnow(),
            articles_found=0,
            articles_created=0,
        )
        db.add(scraping_log)
        await db.flush()

        articles_data = []
        if source.rss_url:
            articles_data = await self.fetch_rss(source)
        else:
            articles_data = await self.fetch_html(source)

        scraping_log.articles_found = len(articles_data)
        saved_count = 0

        for data in articles_data:
            try:
                result = await db.execute(
                    select(Article).where(Article.url == data["url"])
                )
                if result.scalar_one_or_none():
                    continue

                # Единый inference по заголовку (как при обучении Stage 21).
                # Выполняется в отдельном потоке, чтобы не блокировать event loop.
                sentiment_score, rubert_label, sentiment_confidence = await asyncio.to_thread(
                    analyze_title, data["title"], source.language
                )
                sentiment_label = (
                    _resolve_sentiment_label(rubert_label) if rubert_label else None
                )

                # Skip sentiment fields if model returned None (unsupported language or inference failure)
                if sentiment_score is None:
                    sentiment_score = None
                    sentiment_label = None
                if sentiment_confidence is None:
                    sentiment_confidence = None

                article_id = await self._save_article(
                    db=db,
                    data=data,
                    source_id=source.id,
                    sentiment_score=sentiment_score,
                    sentiment_label=sentiment_label,
                    sentiment_confidence=sentiment_confidence,
                    published_at=data["published_at"],
                )

                try:
                    await manager.broadcast({
                        "type": "NEW_ARTICLE",
                        "data": {
                            "id": article_id,
                            "title": data["title"],
                            "content": data.get("content"),
                            "sentiment_score": float(sentiment_score) if sentiment_score else None,
                            "source": source.name,
                            "published_at": str(data["published_at"]),
                        },
                    })
                except Exception:
                    pass

                saved_count += 1
            except Exception as e:
                logger.error(f"Error saving article {data.get('url')}: {e}")
                self.errors.append(f"Save error: {str(e)}")
                try:
                    await db.rollback()
                except Exception:
                    pass

        # Update scraping log
        scraping_log.status = "success"
        scraping_log.finished_at = datetime.utcnow()
        scraping_log.articles_created = saved_count
        await db.commit()

        return saved_count

    async def scrape_with_parsers(self, db: AsyncSession) -> int:
        """Collect articles from all dedicated parser modules."""
        # Create a general scraping log for parser run
        scraping_log = ScrapingLog(
            source_id=None,
            status="running",
            started_at=datetime.utcnow(),
            articles_found=0,
            articles_created=0,
        )
        db.add(scraping_log)
        await db.flush()

        try:
            articles_data = await parse_all_sources()
        except Exception as e:
            logger.error(f"Error collecting articles from parsers: {e}")
            scraping_log.status = "error"
            scraping_log.error_message = str(e)
            scraping_log.finished_at = datetime.utcnow()
            await db.commit()
            return 0

        # Build set of URLs already in DB for this session to avoid
        # persisting duplicates across runs.
        existing_urls: set[str] = set()
        try:
            urls_to_check = [a["link"] for a in articles_data]
            for i in range(0, len(urls_to_check), 100):
                batch = urls_to_check[i : i + 100]
                result = await db.execute(
                    select(Article.url).where(Article.url.in_(batch))
                )
                existing_urls.update(row[0] for row in result.all())
        except Exception as e:
            logger.warning(f"Could not check existing URLs in DB: {e}")

        scraping_log.articles_found = len(articles_data)
        saved_count = 0

        for data in articles_data:
            link = data.get("link", "")
            if link in existing_urls:
                continue

            try:
                # Единый inference по заголовку (parsers — русскоязычные источники).
                sentiment_score, rubert_label, sentiment_confidence = await asyncio.to_thread(
                    analyze_title, data.get("title", ""), "ru"
                )
                sentiment_label = (
                    _resolve_sentiment_label(rubert_label) if rubert_label else None
                )
                if sentiment_score is None:
                    sentiment_score = None
                    sentiment_label = None

                # Resolve source_id from DB by matching source name
                source_name = data.get("source", "")
                source_id = None
                if source_name:
                    result = await db.execute(
                        select(NewsSource).where(NewsSource.name == source_name)
                    )
                    source = result.scalar_one_or_none()
                    source_id = source.id if source else None

                if source_id is None:
                    logger.warning(
                        f"scrape_with_parsers: source '{source_name}' not found in DB, skipping article"
                    )
                    continue

                # Convert date to datetime if it's a string
                published_at = data.get("date")
                if isinstance(published_at, str):
                    from datetime import datetime as _dt

                    try:
                        published_at = _dt.fromisoformat(published_at)
                    except ValueError:
                        published_at = _dt.utcnow()

                article_id = await self._save_article(
                    db=db,
                    data={
                        "title": data["title"],
                        "url": link,
                        "content": data.get("text", ""),
                        "summary": data.get("text", ""),
                    },
                    source_id=source_id,
                    sentiment_score=sentiment_score,
                    sentiment_label=sentiment_label,
                    sentiment_confidence=sentiment_confidence,
                    published_at=published_at or datetime.utcnow(),
                )

                try:
                    await manager.broadcast(
                        {
                            "type": "NEW_ARTICLE",
                            "data": {
                                "id": article_id,
                                "title": data["title"],
                                "content": data.get("text", ""),
                                "sentiment_score": float(sentiment_score) if sentiment_score else None,
                                "source": data.get("source", ""),
                                "published_at": str(published_at or datetime.utcnow()),
                            },
                        }
                    )
                except Exception:
                    pass

                saved_count += 1
            except Exception as e:
                logger.error(f"Error saving article {data.get('link')}: {e}")
                self.errors.append(f"Save error: {str(e)}")
                try:
                    await db.rollback()
                except Exception:
                    pass

        logger.info(f"scrape_with_parsers: saved {saved_count} articles")

        # Update scraping log
        scraping_log.status = "success"
        scraping_log.finished_at = datetime.utcnow()
        scraping_log.articles_created = saved_count
        await db.commit()

        # Check for sentiment anomalies after scraping
        try:
            await check_anomalies(db)
        except Exception as e:
            logger.error(f"Anomaly check failed: {e}")

        return saved_count

    async def run_scraper(self, db: AsyncSession | None = None):
        if self.is_running:
            logger.warning("Scraper already running")
            return

        self.is_running = True
        self.last_run = datetime.utcnow()
        self.last_run_status = "running"
        self.errors = []
        self.articles_scraped = 0
        self.articles_processed = 0

        async def _run(db_session: AsyncSession):
            await self._load_category_map(db_session)
            result = await db_session.execute(
                select(NewsSource).where(NewsSource.is_active == True)
            )
            sources = result.scalars().all()

            total_saved = 0
            for source in sources:
                try:
                    saved = await self.scrape_source(db_session, source)
                    total_saved += saved
                    self.articles_processed += saved
                except Exception as e:
                    logger.error(f"Scraper error for source {source.name}: {e}")
                    self.errors.append(f"Source {source.name}: {str(e)}")
                    try:
                        await db_session.rollback()
                    except Exception:
                        pass

            self.articles_scraped = total_saved
            self.last_run_status = "success"
            logger.info(f"Scraper completed: {total_saved} articles saved")

        try:
            if db is not None:
                await _run(db)
            else:
                async for db_session in get_db():
                    await _run(db_session)
        except Exception as e:
            self.last_run_status = f"error: {str(e)}"
            logger.error(f"Scraper error: {e}")
        finally:
            self.is_running = False


scraper_service = ScraperService()


async def run_news_scraper(db: AsyncSession | None = None):
    await scraper_service.run_scraper(db)


async def seed_initial_sources(db: AsyncSession) -> int:
    """Seed the news_sources table with initial sources (Russian only)."""
    result = await db.execute(select(NewsSource))
    existing_sources = result.scalars().all()
    existing_names = {s.name for s in existing_sources}
    existing_urls = {s.url for s in existing_sources}

    # Only Russian sources
    initial_sources = [
        {
            "name": "Habr IT",
            "url": "https://habr.com",
            "rss_url": "https://habr.com/ru/rss/all/all/",
            "language": "ru",
            "country": "RU",
            "is_active": True,
        },
        {
            "name": "RBC News",
            "url": "https://rbc.ru",
            "rss_url": "https://rssexport.rbc.ru/rbcnews/news/30/full.rss",
            "language": "ru",
            "country": "RU",
            "is_active": True,
        },
        {
            "name": "Lenta.ru Main",
            "url": "https://lenta.ru",
            "rss_url": "https://lenta.ru/rss/top7",
            "language": "ru",
            "country": "RU",
            "is_active": True,
        },
        {
            "name": "RIA Novosti",
            "url": "https://ria.ru",
            "rss_url": "https://ria.ru/export/rss2/index.xml",
            "language": "ru",
            "country": "RU",
            "is_active": True,
        },
        {
            "name": "Kommersant",
            "url": "https://kommersant.ru",
            "rss_url": "https://www.kommersant.ru/RSS/news.xml",
            "language": "ru",
            "country": "RU",
            "is_active": True,
        },
        {
            "name": "TASS Main",
            "url": "https://tass.ru",
            "rss_url": "https://tass.ru/rss/v2.xml",
            "language": "ru",
            "country": "RU",
            "is_active": True,
        },
        {
            "name": "Vedomosti",
            "url": "https://www.vedomosti.ru",
            "rss_url": "https://www.vedomosti.ru/rss/news",
            "language": "ru",
            "country": "RU",
            "is_active": True,
        },
        {
            "name": "Interfax",
            "url": "https://www.interfax.ru",
            "rss_url": "https://www.interfax.ru/rss.asp",
            "language": "ru",
            "country": "RU",
            "is_active": True,
        },
        {
            "name": "Habr Main",
            "url": "https://habr.com/ru",
            "rss_url": "https://habr.com/ru/rss/hubs/all/",
            "language": "ru",
            "country": "RU",
            # Дублирует Habr IT (тот же фид /ru/rss/articles/) — отключён.
            "is_active": False,
        },
        {
            "name": "CNews",
            "url": "https://www.cnews.ru",
            "rss_url": "https://www.cnews.ru/inc/rss/news.xml",
            "language": "ru",
            "country": "RU",
            "is_active": True,
        },
        {
            "name": "3DNews Hardware",
            "url": "https://3dnews.ru",
            "rss_url": "https://3dnews.ru/news/rss/",
            "language": "ru",
            "country": "RU",
            "is_active": True,
        },
        {
            "name": "RBC Trends",
            "url": "https://trends.rbc.ru",
            "rss_url": "https://trends.rbc.ru/rss",
            "language": "ru",
            "country": "RU",
            # RSS-фид отдаёт 404 (RBC удалил ленту) — отключён.
            "is_active": False,
        },
    ]

    missing = []
    for s in initial_sources:
        if s["name"] in existing_names:
            continue
        if s["url"] in existing_urls:
            continue
        missing.append(s)

    if not missing:
        logger.info("All initial sources already present, skipping seed")
        return 0

    added_count = 0
    for source_data in missing:
        source = NewsSource(**source_data)
        db.add(source)
        logger.info(f"Added initial source: {source.name} ({source.rss_url})")
        added_count += 1

    try:
        await db.commit()
        logger.info(f"Successfully seeded {added_count} initial news sources")
        return added_count
    except Exception as e:
        await db.rollback()
        logger.error(f"Error seeding sources: {e}")
        return 0
