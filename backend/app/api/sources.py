from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Article, NewsSource, SentimentLabel
from app.schemas import (
    NewsSourceCreate,
    NewsSourceResponse,
    NewsSourceUpdate,
)

router = APIRouter(prefix="/sources", tags=["Sources"])


@router.get("", response_model=list[NewsSourceResponse])
async def list_sources(
    db: Annotated[AsyncSession, Depends(get_db)],
    active_only: bool = Query(default=True),
    search: Optional[str] = Query(default=None, max_length=200),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    query = select(NewsSource)
    if active_only:
        query = query.where(NewsSource.is_active == True)
    if search:
        query = query.where(NewsSource.name.ilike(f"%{search}%"))
    query = query.order_by(NewsSource.name)
    query = query.offset((page - 1) * page_size).limit(page_size)
    result = await db.execute(query)
    return list(result.scalars().all())


@router.get("/count", response_model=dict)
async def count_sources(
    db: Annotated[AsyncSession, Depends(get_db)],
    active_only: bool = Query(default=True),
    search: Optional[str] = Query(default=None, max_length=200),
):
    query = select(func.count(NewsSource.id))
    if active_only:
        query = query.where(NewsSource.is_active == True)
    if search:
        query = query.where(NewsSource.name.ilike(f"%{search}%"))
    result = await db.execute(query)
    return {"total": result.scalar_one()}


@router.get("/stats", response_model=list[dict])
async def source_stats(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(default=30, ge=1, le=365),
    limit: int = Query(default=20, ge=1, le=100),
):
    """Aggregate per-source article counts and sentiment averages."""
    from datetime import datetime, timedelta

    since = datetime.utcnow() - timedelta(days=days)
    query = (
        select(
            NewsSource.id.label("source_id"),
            NewsSource.name.label("name"),
            NewsSource.url.label("url"),
            NewsSource.is_active.label("is_active"),
            func.count(Article.id).label("articles"),
            func.avg(Article.sentiment_score).label("avg_score"),
            func.sum(
                case((Article.sentiment_label == SentimentLabel.POSITIVE, 1), else_=0)
            ).label("positive"),
            func.sum(
                case((Article.sentiment_label == SentimentLabel.NEGATIVE, 1), else_=0)
            ).label("negative"),
            func.sum(
                case((Article.sentiment_label == SentimentLabel.NEUTRAL, 1), else_=0)
            ).label("neutral"),
        )
        .outerjoin(Article, (NewsSource.id == Article.source_id) & (Article.published_at >= since))
        .group_by(NewsSource.id, NewsSource.name, NewsSource.url, NewsSource.is_active)
        .order_by(func.count(Article.id).desc())
        .limit(limit)
    )
    result = await db.execute(query)
    rows = result.all()
    total = sum((row.articles or 0) for row in rows)
    return [
        {
            "id": row.source_id,
            "name": row.name,
            "url": row.url,
            "is_active": row.is_active,
            "articles": row.articles or 0,
            "avg_score": round(float(row.avg_score), 4) if row.avg_score is not None else 0.0,
            "positive": row.positive or 0,
            "negative": row.negative or 0,
            "neutral": row.neutral or 0,
            "share": round((row.articles or 0) / total * 100, 1) if total > 0 else 0.0,
        }
        for row in rows
    ]


@router.get("/total-articles", response_model=dict)
async def total_articles(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(default=30, ge=1, le=365),
):
    from datetime import datetime, timedelta

    since = datetime.utcnow() - timedelta(days=days)
    result = await db.execute(
        select(func.count(Article.id)).where(Article.published_at >= since)
    )
    return {"total": result.scalar_one()}


@router.post("", response_model=NewsSourceResponse, status_code=201)
async def create_source(
    data: NewsSourceCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    source = NewsSource(**data.model_dump())
    db.add(source)
    await db.commit()
    await db.refresh(source)
    return source


@router.patch("/{source_id}", response_model=NewsSourceResponse)
async def update_source(
    source_id: int,
    data: NewsSourceUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(NewsSource).where(NewsSource.id == source_id))
    source = result.scalar_one_or_none()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(source, field, value)
    await db.commit()
    await db.refresh(source)
    return source


@router.patch("/{source_id}/toggle", response_model=NewsSourceResponse)
async def toggle_source(
    source_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(NewsSource).where(NewsSource.id == source_id))
    source = result.scalar_one_or_none()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    source.is_active = not source.is_active
    await db.commit()
    await db.refresh(source)
    return source


@router.delete("/{source_id}", status_code=204)
async def delete_source(
    source_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(select(NewsSource).where(NewsSource.id == source_id))
    source = result.scalar_one_or_none()
    if not source:
        raise HTTPException(status_code=404, detail="Source not found")
    await db.delete(source)
    await db.commit()