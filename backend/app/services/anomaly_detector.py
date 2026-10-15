import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import Article, NewsSource
from app.services.telegram import send_telegram_alert

logger = logging.getLogger(__name__)

# Anomaly thresholds
NEGATIVE_SPIKE_THRESHOLD = 0.20
INDEX_DROP_THRESHOLD = 0.15
MIN_ARTICLES_FOR_ANALYSIS = 5
ANALYSIS_PERIOD_DAYS = 1
COOLDOWN_MINUTES = 30

_last_alert_time: Optional[datetime] = None


@dataclass
class PeriodStats:
    total: int
    negative_count: int
    avg_score: float
    top_source: str


async def check_anomalies(db: AsyncSession) -> None:
    """Check for sentiment anomalies and send Telegram alerts if found.

    Compares recent sentiment (last ANALYSIS_PERIOD_DAYS) with the previous
    period of equal length. Sends alerts for:
    1. Sharp increase in negative sentiment (percentage)
    2. Sharp drop in overall sentiment index

    Args:
        db: Active async database session.
    """
    global _last_alert_time

    # Check if Telegram is configured
    settings = get_settings()
    if not settings.TELEGRAM_BOT_TOKEN or not settings.TELEGRAM_CHAT_ID:
        return

    # Cooldown check
    if _last_alert_time is not None:
        elapsed = datetime.utcnow() - _last_alert_time
        if elapsed < timedelta(minutes=COOLDOWN_MINUTES):
            return

    try:
        now = datetime.utcnow()
        current_since = now - timedelta(days=ANALYSIS_PERIOD_DAYS)
        previous_since = now - timedelta(days=ANALYSIS_PERIOD_DAYS * 2)

        current_articles = await _get_period_stats(db, current_since, now)
        previous_articles = await _get_period_stats(db, previous_since, current_since)

        if current_articles.total < MIN_ARTICLES_FOR_ANALYSIS:
            return

        alerts = []

        if previous_articles.total >= MIN_ARTICLES_FOR_ANALYSIS:
            neg_change = (
                current_articles.negative_count - previous_articles.negative_count
            )
            neg_change_pct = neg_change / max(previous_articles.negative_count, 1)

            if neg_change_pct > NEGATIVE_SPIKE_THRESHOLD and neg_change > 0:
                alerts.append(
                    f"⚠️ <b>Негативный всплеск!</b>\n"
                    f"Негативных статей выросло на <b>{round(neg_change_pct * 100)}%</b>\n"
                    f"Было: {previous_articles.negative_count}, Стало: {current_articles.negative_count}\n"
                    f"Источник: {current_articles.top_source}\n"
                    f"Период: последние {ANALYSIS_PERIOD_DAYS} день"
                )

            current_avg = current_articles.avg_score or 0
            previous_avg = previous_articles.avg_score or 0
            if previous_avg != 0:
                avg_change = (current_avg - previous_avg) / abs(previous_avg)
                if avg_change < -INDEX_DROP_THRESHOLD:
                    alerts.append(
                        f"⚠️ <b>Резкое падение индекса тональности!</b>\n"
                        f"Индекс упал до <b>{round(current_avg * 100)}</b>.\n"
                        f"Изменение: {round(avg_change * 100)}%\n"
                        f"Период: последние {ANALYSIS_PERIOD_DAYS} день\n"
                        f"Проверьте ленту новостей!"
                    )

        for alert in alerts:
            success = await send_telegram_alert(alert)
            if success:
                _last_alert_time = datetime.utcnow()
            await asyncio.sleep(2)

    except Exception as e:
        logger.error(f"Error checking anomalies: {e}")


async def _get_period_stats(
    db: AsyncSession, since: datetime, until: datetime
) -> PeriodStats:
    """Get article stats for a time period."""
    total_result = await db.execute(
        select(func.count(Article.id)).where(
            Article.published_at >= since, Article.published_at < until
        )
    )
    total = total_result.scalar_one()

    neg_result = await db.execute(
        select(func.count(Article.id)).where(
            Article.published_at >= since,
            Article.published_at < until,
            Article.sentiment_score < -0.1,
        )
    )
    negative_count = neg_result.scalar_one()

    avg_result = await db.execute(
        select(func.avg(Article.sentiment_score)).where(
            Article.published_at >= since,
            Article.published_at < until,
        )
    )
    avg_score = avg_result.scalar_one() or 0.0

    source_result = await db.execute(
        select(NewsSource.name, func.count(Article.id).label("cnt"))
        .join(Article, Article.source_id == NewsSource.id)
        .where(
            Article.published_at >= since,
            Article.published_at < until,
        )
        .group_by(NewsSource.name)
        .order_by(func.count(Article.id).desc())
        .limit(1)
    )
    top_source = source_result.scalar_one_or_none()
    top_source_name = top_source[0] if top_source else "Неизвестно"

    return PeriodStats(
        total=total,
        negative_count=negative_count,
        avg_score=avg_score,
        top_source=top_source_name,
    )
