from datetime import datetime, timedelta
from typing import Annotated, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import case, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from app.database import get_db
from app.models import Article, NewsSource, SentimentLabel
from app.schemas import (
    SourceListResponse,
    SourceListItemResponse,
    SourceStatsResponse,
    SourceSummaryResponse,
    SourceTrendInfo,
    NewsSourceCreate,
    NewsSourceResponse,
    NewsSourceUpdate,
)
from app.api.deps import require_admin

router = APIRouter(prefix="/sources", tags=["Sources"])

VALID_SORTS = {"name", "articles", "avg_score", "share", "updated_at"}
VALID_ORDERS = {"asc", "desc"}


@router.get("", response_model=SourceListResponse)
async def list_sources(
    db: Annotated[AsyncSession, Depends(get_db)],
    active_only: bool = Query(default=True),
    search: Optional[str] = Query(default=None, max_length=200),
    sort: str = Query(default="name", pattern=f"^({'|'.join(VALID_SORTS)})$"),
    order: str = Query(default="asc", pattern=f"^({'|'.join(VALID_ORDERS)})$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    base = select(NewsSource)
    if active_only:
        base = base.where(NewsSource.is_active.is_(True))
    if search:
        term = f"%{search}%"
        base = base.where(
            or_(
                NewsSource.name.ilike(term),
                NewsSource.url.ilike(term),
                NewsSource.rss_url.ilike(term),
                NewsSource.country.ilike(term),
                NewsSource.language.ilike(term),
            )
        )

    count_q = select(func.count(NewsSource.id)).select_from(base.subquery())
    total = (await db.execute(count_q)).scalar_one()
    total_pages = (total + page_size - 1) // page_size if total > 0 else 0

    total_articles_q = select(func.count(Article.id))
    total_articles = (await db.execute(total_articles_q)).scalar_one() or 0

    last_article_subq = (
        select(Article.source_id, func.max(Article.published_at).label("last_at"))
        .group_by(Article.source_id)
        .subquery()
    )

    data_q = (
        select(
            NewsSource,
            func.count(Article.id).label("articles_count"),
            func.avg(Article.sentiment_score).label("avg_score"),
            last_article_subq.c.last_at.label("last_article_at"),
        )
        .outerjoin(Article, NewsSource.id == Article.source_id)
        .outerjoin(last_article_subq, NewsSource.id == last_article_subq.c.source_id)
        .group_by(NewsSource.id, last_article_subq.c.last_at)
    )

    sort_map = {
        "name": NewsSource.name,
        "updated_at": NewsSource.updated_at,
        "articles": func.count(Article.id),
        "avg_score": func.avg(Article.sentiment_score),
        "share": func.count(Article.id),
    }
    sort_col = sort_map[sort]
    if order == "desc":
        sort_col = sort_col.desc()
    data_q = data_q.order_by(sort_col)
    data_q = data_q.offset((page - 1) * page_size).limit(page_size)

    result = await db.execute(data_q)
    rows = result.all()

    items = []
    for row in rows:
        source = row.NewsSource
        articles_count = row.articles_count or 0
        avg_score = (
            round(float(row.avg_score), 4) if row.avg_score is not None else None
        )
        share = (
            round(articles_count / total_articles * 100, 1)
            if total_articles > 0
            else 0.0
        )
        items.append(
            SourceListItemResponse(
                id=source.id,
                name=source.name,
                url=source.url,
                rss_url=source.rss_url,
                language=source.language,
                country=source.country,
                is_active=source.is_active,
                created_at=source.created_at,
                updated_at=source.updated_at,
                last_article_at=row.last_article_at,
                articles_count=articles_count,
                avg_score=avg_score,
                share=share,
            )
        )

    return SourceListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/summary", response_model=SourceSummaryResponse)
async def source_summary(
    db: Annotated[AsyncSession, Depends(get_db)],
):
    total_sources_q = select(func.count(NewsSource.id))
    total_sources = (await db.execute(total_sources_q)).scalar_one() or 0

    active_sources_q = select(func.count(NewsSource.id)).where(
        NewsSource.is_active.is_(True)
    )
    active_sources = (await db.execute(active_sources_q)).scalar_one() or 0

    total_articles_q = select(func.count(Article.id))
    total_articles = (await db.execute(total_articles_q)).scalar_one() or 0

    avg_score_q = select(func.avg(Article.sentiment_score))
    avg_score = (await db.execute(avg_score_q)).scalar_one()
    avg_score = round(float(avg_score), 4) if avg_score is not None else 0.0

    last_update_q = select(func.max(Article.updated_at))
    last_update = (await db.execute(last_update_q)).scalar_one()

    return SourceSummaryResponse(
        total_sources=total_sources,
        active_sources=active_sources,
        total_articles=total_articles,
        avg_score=avg_score,
        last_update=last_update,
    )


@router.get("/stats", response_model=list[SourceStatsResponse])
async def source_stats(
    db: Annotated[AsyncSession, Depends(get_db)],
    days: int = Query(default=30, ge=1, le=365),
):
    now = datetime.utcnow()
    current_since = now - timedelta(days=days)
    previous_since = now - timedelta(days=2 * days)

    current_q = (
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
            func.max(Article.published_at).label("last_article_at"),
        )
        .outerjoin(
            Article,
            (NewsSource.id == Article.source_id) & (Article.published_at >= current_since),
        )
        .group_by(
            NewsSource.id,
            NewsSource.name,
            NewsSource.url,
            NewsSource.is_active,
        )
    )

    previous_q = (
        select(
            NewsSource.id,
            func.count(Article.id).label("articles"),
            func.avg(Article.sentiment_score).label("avg_score"),
        )
        .outerjoin(
            Article,
            (NewsSource.id == Article.source_id)
            & (Article.published_at >= previous_since)
            & (Article.published_at < current_since),
        )
        .group_by(NewsSource.id)
    )

    current_result = await db.execute(current_q)
    current_map = {row.source_id: row for row in current_result.all()}

    previous_result = await db.execute(previous_q)
    previous_map = {row.id: row for row in previous_result.all()}

    total_articles = sum(
        (row.articles or 0) for row in current_map.values()
    )

    items = []
    for source_id, row in current_map.items():
        articles = row.articles or 0
        share = round(articles / total_articles * 100, 1) if total_articles > 0 else 0.0
        avg_score = (
            round(float(row.avg_score), 4) if row.avg_score is not None else 0.0
        )

        prev = previous_map.get(source_id)
        prev_articles = prev.articles or 0 if prev else 0
        prev_avg = (
            round(float(prev.avg_score), 4)
            if prev and prev.avg_score is not None
            else 0.0
        )

        trend = SourceTrendInfo(
            articles_current=articles,
            articles_previous=prev_articles,
            articles_delta=articles - prev_articles,
            avg_score_current=avg_score,
            avg_score_previous=prev_avg,
            avg_score_delta=round(avg_score - prev_avg, 4),
        )

        items.append(
            SourceStatsResponse(
                source_id=row.source_id,
                name=row.name,
                url=row.url,
                is_active=row.is_active,
                articles=articles,
                share=share,
                avg_score=avg_score,
                positive=row.positive or 0,
                negative=row.negative or 0,
                neutral=row.neutral or 0,
                last_article_at=row.last_article_at,
                trend=trend,
            )
        )

    items.sort(key=lambda s: s.articles, reverse=True)
    return items


@router.post("", response_model=NewsSourceResponse, status_code=status.HTTP_201_CREATED)
async def create_source(
    data: NewsSourceCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated = Depends(require_admin),
):
    existing = (await db.execute(select(NewsSource).where(NewsSource.url == data.url))).scalar_one_or_none()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Source with url '{data.url}' already exists",
        )
    source = NewsSource(**data.model_dump())
    db.add(source)
    try:
        await db.commit()
    except IntegrityError as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Source with url '{data.url}' already exists",
        )
    await db.refresh(source)
    return source


@router.patch("/{source_id}", response_model=NewsSourceResponse)
async def update_source(
    source_id: int,
    data: NewsSourceUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated = Depends(require_admin),
):
    result = await db.execute(select(NewsSource).where(NewsSource.id == source_id))
    source = result.scalar_one_or_none()
    if not source:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")

    dump = data.model_dump(exclude_unset=True)
    if "url" in dump and dump["url"] != source.url:
        existing = (await db.execute(select(NewsSource).where(NewsSource.url == dump["url"]))).scalar_one_or_none()
        if existing and existing.id != source_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=f"Source with url '{dump['url']}' already exists",
            )

    for field, value in dump.items():
        setattr(source, field, value)

    try:
        await db.commit()
    except IntegrityError as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Source with url '{dump.get('url', source.url)}' already exists",
        )
    await db.refresh(source)
    return source


@router.patch("/{source_id}/toggle", response_model=NewsSourceResponse)
async def toggle_source(
    source_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated = Depends(require_admin),
):
    result = await db.execute(select(NewsSource).where(NewsSource.id == source_id))
    source = result.scalar_one_or_none()
    if not source:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")
    source.is_active = not source.is_active
    await db.commit()
    await db.refresh(source)
    return source


@router.delete("/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_source(
    source_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated = Depends(require_admin),
):
    result = await db.execute(select(NewsSource).where(NewsSource.id == source_id))
    source = result.scalar_one_or_none()
    if not source:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")

    articles_count = (await db.execute(
        select(func.count(Article.id)).where(Article.source_id == source_id)
    )).scalar_one()

    if articles_count > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Cannot delete source '{source.name}' because it has {articles_count} "
                f"associated articles. Deactivate the source instead."
            ),
        )

    await db.delete(source)
    await db.commit()
