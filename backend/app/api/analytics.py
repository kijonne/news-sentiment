from datetime import datetime, timedelta
from collections import Counter
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Article, NewsSource, SentimentLabel
from app.schemas import (
    ArticleListResponse,
    ArticleResponse,
    SentimentBySource,
    SentimentStatsResponse,
    SentimentTrendPoint,
    SentimentTrendResponse,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/stats", response_model=SentimentStatsResponse)
async def get_sentiment_stats(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(default=30, ge=1, le=365),
    source_id: int | None = Query(default=None),
):
    since = datetime.utcnow() - timedelta(days=days)

    query = select(
        func.count(Article.id).label("total"),
        func.sum(func.case((Article.sentiment_label == SentimentLabel.POSITIVE, 1), else_=0)).label("positive"),
        func.sum(func.case((Article.sentiment_label == SentimentLabel.NEGATIVE, 1), else_=0)).label("negative"),
        func.sum(func.case((Article.sentiment_label == SentimentLabel.NEUTRAL, 1), else_=0)).label("neutral"),
        func.avg(Article.sentiment_score).label("avg_score"),
    ).where(Article.published_at >= since)

    if source_id:
        query = query.where(Article.source_id == source_id)

    result = await db.execute(query)
    row = result.one()

    total = row.total or 0
    positive = row.positive or 0
    negative = row.negative or 0
    neutral = row.neutral or 0
    avg_score = float(row.avg_score) if row.avg_score is not None else 0.0

    return SentimentStatsResponse(
        total_articles=total,
        positive_count=positive,
        negative_count=negative,
        neutral_count=neutral,
        positive_percentage=round((positive / total * 100) if total > 0 else 0, 2),
        negative_percentage=round((negative / total * 100) if total > 0 else 0, 2),
        neutral_percentage=round((neutral / total * 100) if total > 0 else 0, 2),
        average_score=round(avg_score, 4),
    )


@router.get("/trend", response_model=list[SentimentTrendPoint])
async def get_sentiment_trend(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(default=30, ge=1, le=365),
    source_id: int | None = Query(default=None),
    interval: str = Query(default="day", pattern="^(day|week|month)$"),
):
    since = datetime.utcnow() - timedelta(days=days)

    if interval == "day":
        date_trunc = func.date_trunc("day", Article.published_at)
        date_format = "%Y-%m-%d"
    elif interval == "week":
        date_trunc = func.date_trunc("week", Article.published_at)
        date_format = "%Y-%W"
    else:
        date_trunc = func.date_trunc("month", Article.published_at)
        date_format = "%Y-%m"

    query = (
        select(
            date_trunc.label("period"),
            func.sum(func.case((Article.sentiment_label == SentimentLabel.POSITIVE, 1), else_=0)).label("positive"),
            func.sum(func.case((Article.sentiment_label == SentimentLabel.NEGATIVE, 1), else_=0)).label("negative"),
            func.sum(func.case((Article.sentiment_label == SentimentLabel.NEUTRAL, 1), else_=0)).label("neutral"),
            func.avg(Article.sentiment_score).label("avg_score"),
            func.avg(
                func.case(
                    (Article.sentiment_label == SentimentLabel.POSITIVE, Article.sentiment_score),
                    else_=None,
                )
            ).label("positive_avg_score"),
            func.avg(
                func.case(
                    (Article.sentiment_label == SentimentLabel.NEGATIVE, Article.sentiment_score),
                    else_=None,
                )
            ).label("negative_avg_score"),
        )
        .where(Article.published_at >= since)
        .group_by(date_trunc)
        .order_by(date_trunc)
    )

    if source_id:
        query = query.where(Article.source_id == source_id)

    result = await db.execute(query)
    rows = result.all()

    trend = []
    for row in rows:
        period_dt = row.period
        if period_dt:
            trend.append(
                SentimentTrendPoint(
                    date=period_dt.strftime(date_format),
                    sentiment_score=round(float(row.avg_score), 4) if row.avg_score is not None else 0.0,
                    positive=row.positive or 0,
                    negative=row.negative or 0,
                    neutral=row.neutral or 0,
                    avg_score=round(float(row.avg_score), 4) if row.avg_score is not None else 0.0,
                    positive_avg_score=(
                        round(float(row.positive_avg_score), 4)
                        if row.positive_avg_score is not None
                        else 0.0
                    ),
                    negative_avg_score=(
                        round(float(row.negative_avg_score), 4)
                        if row.negative_avg_score is not None
                        else 0.0
                    ),
                )
            )

    return trend


@router.get("/sentiment-trend", response_model=list[SentimentTrendResponse])
async def get_sentiment_trend_simple(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(default=7, ge=1, le=365),
    source_id: int | None = Query(default=None),
):
    since = datetime.utcnow() - timedelta(days=days)

    # Use date() function to extract date from datetime for grouping
    date_col = func.date(Article.published_at)

    query = (
        select(
            date_col.label("date"),
            func.avg(Article.sentiment_score).label("sentiment"),
            func.count(Article.id).label("count"),
        )
        .where(Article.published_at >= since)
        .group_by(date_col)
        .order_by(date_col)
    )

    if source_id:
        query = query.where(Article.source_id == source_id)

    result = await db.execute(query)
    rows = result.all()

    return [
        SentimentTrendResponse(
            date=row.date.isoformat() if row.date else "",
            sentiment=round(float(row.sentiment), 4) if row.sentiment is not None else 0.0,
            count=row.count or 0,
        )
        for row in rows
    ]


@router.get("/by-source", response_model=list[SentimentBySource])
async def get_sentiment_by_source(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(default=30, ge=1, le=365),
    limit: int = Query(default=20, ge=1, le=100),
):
    since = datetime.utcnow() - timedelta(days=days)

    query = (
        select(
            NewsSource.id.label("source_id"),
            NewsSource.name.label("source_name"),
            func.count(Article.id).label("total"),
            func.sum(func.case((Article.sentiment_label == SentimentLabel.POSITIVE, 1), else_=0)).label("positive"),
            func.sum(func.case((Article.sentiment_label == SentimentLabel.NEGATIVE, 1), else_=0)).label("negative"),
            func.sum(func.case((Article.sentiment_label == SentimentLabel.NEUTRAL, 1), else_=0)).label("neutral"),
            func.avg(Article.sentiment_score).label("avg_score"),
        )
        .join(Article, NewsSource.id == Article.source_id)
        .where(Article.published_at >= since)
        .group_by(NewsSource.id, NewsSource.name)
        .order_by(func.count(Article.id).desc())
        .limit(limit)
    )

    result = await db.execute(query)
    rows = result.all()

    return [
        SentimentBySource(
            source_id=row.source_id,
            source_name=row.source_name,
            total_articles=row.total or 0,
            positive_count=row.positive or 0,
            negative_count=row.negative or 0,
            neutral_count=row.neutral or 0,
            avg_score=round(float(row.avg_score), 4) if row.avg_score is not None else 0.0,
        )
        for row in rows
    ]


@router.get("/recent-articles", response_model=list[ArticleResponse])
async def get_recent_articles(
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(default=20, ge=1, le=100),
):
    result = await db.execute(
        select(Article)
        .order_by(Article.published_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


@router.get("/articles", response_model=ArticleListResponse)
async def get_articles(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    source_id: int | None = Query(default=None),
    sentiment_label: SentimentLabel | None = Query(default=None),
    days: int = Query(default=30, ge=1, le=365),
    search: str | None = Query(default=None, max_length=200),
):
    since = datetime.utcnow() - timedelta(days=days)

    base_query = select(Article).where(Article.published_at >= since)
    count_query = select(func.count(Article.id)).where(Article.published_at >= since)

    if source_id:
        base_query = base_query.where(Article.source_id == source_id)
        count_query = count_query.where(Article.source_id == source_id)

    if sentiment_label:
        base_query = base_query.where(Article.sentiment_label == sentiment_label)
        count_query = count_query.where(Article.sentiment_label == sentiment_label)

    if search:
        search_term = f"%{search}%"
        base_query = base_query.where(Article.title.ilike(search_term))
        count_query = count_query.where(Article.title.ilike(search_term))

    base_query = base_query.order_by(Article.published_at.desc())
    base_query = base_query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    result = await db.execute(base_query)
    articles = result.scalars().all()

    return ArticleListResponse(
        items=articles,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get("/articles/{article_id}", response_model=ArticleResponse)
async def get_article(
    article_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(Article).where(Article.id == article_id))
    article = result.scalar_one_or_none()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")
    return article


@router.get("/sources", response_model=list[dict])
async def get_sources(
    db: Annotated[AsyncSession, Depends(get_db)],
    active_only: bool = Query(default=True),
):
    query = select(NewsSource.id, NewsSource.name, NewsSource.url, NewsSource.language, NewsSource.is_active)
    if active_only:
        query = query.where(NewsSource.is_active == True)
    query = query.order_by(NewsSource.name)

    result = await db.execute(query)
    return [
        {"id": row.id, "name": row.name, "url": row.url, "language": row.language, "is_active": row.is_active}
        for row in result.all()
    ]


STOP_WORDS = {
    "the", "and", "for", "are", "but", "not", "you", "all", "can", "had",
    "her", "was", "one", "our", "out", "has", "have", "from", "been", "some",
    "them", "than", "its", "over", "such", "that", "with", "will", "this",
    "each", "make", "like", "into", "time", "very", "when", "come", "could",
    "now", "more", "other", "then", "call", "first", "any", "these", "their",
    "what", "which", "who", "also", "about", "just", "into", "only", "would",
}


@router.get("/keywords", response_model=list[dict])
async def get_keywords(
    db: Annotated[AsyncSession, Depends(get_db)],
    limit: int = Query(default=20, ge=1, le=100),
):
    result = await db.execute(
        select(Article.title, Article.content)
        .order_by(Article.published_at.desc())
        .limit(200)
    )
    rows = result.all()

    counter: Counter[str, int] = Counter()
    for title, content in rows:
        text = f"{title or ''} {content or ''}".lower()
        words = [w.strip(".,!?;:\"'()[]{}") for w in text.split()]
        words = [
            w for w in words
            if len(w) >= 3 and w.isalpha() and w not in STOP_WORDS
        ]
        counter.update(words)

    return [
        {"word": word, "count": count}
        for word, count in counter.most_common(limit)
    ]