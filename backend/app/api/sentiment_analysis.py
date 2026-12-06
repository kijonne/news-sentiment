from typing import Annotated
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import SentimentAnalysis, Article, UserArticle
from app.schemas import SentimentAnalysisResponse, SentimentAnalysisListResponse
from app.api.deps import require_moderator

router = APIRouter(prefix="/sentiment-analysis", tags=["Sentiment Analysis"])


@router.get("", response_model=SentimentAnalysisListResponse)
async def list_sentiment_analyses(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated = Depends(require_moderator),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    article_id: int | None = Query(default=None),
    user_article_id: int | None = Query(default=None),
    model_name: str | None = Query(default=None),
    is_current: bool | None = Query(default=None),
):
    base_query = select(SentimentAnalysis)
    count_query = select(func.count(SentimentAnalysis.id))

    if article_id is not None:
        base_query = base_query.where(SentimentAnalysis.article_id == article_id)
        count_query = count_query.where(SentimentAnalysis.article_id == article_id)

    if user_article_id is not None:
        base_query = base_query.where(SentimentAnalysis.user_article_id == user_article_id)
        count_query = count_query.where(SentimentAnalysis.user_article_id == user_article_id)

    if model_name is not None:
        base_query = base_query.where(SentimentAnalysis.model_name == model_name)
        count_query = count_query.where(SentimentAnalysis.model_name == model_name)

    if is_current is not None:
        base_query = base_query.where(SentimentAnalysis.is_current == is_current)
        count_query = count_query.where(SentimentAnalysis.is_current == is_current)

    base_query = base_query.order_by(SentimentAnalysis.analyzed_at.desc())
    base_query = base_query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()
    result = await db.execute(base_query)
    items = result.scalars().all()

    return SentimentAnalysisListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get("/article/{article_id}/latest", response_model=SentimentAnalysisResponse | None)
async def get_latest_sentiment_for_article(
    article_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated = Depends(require_moderator),
):
    result = await db.execute(
        select(SentimentAnalysis)
        .where(
            SentimentAnalysis.article_id == article_id,
            SentimentAnalysis.is_current.is_(True)
        )
        .order_by(SentimentAnalysis.analyzed_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


@router.get("/user-article/{user_article_id}/latest", response_model=SentimentAnalysisResponse | None)
async def get_latest_sentiment_for_user_article(
    user_article_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated = Depends(require_moderator),
):
    result = await db.execute(
        select(SentimentAnalysis)
        .where(
            SentimentAnalysis.user_article_id == user_article_id,
            SentimentAnalysis.is_current.is_(True)
        )
        .order_by(SentimentAnalysis.analyzed_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


@router.get("/models")
async def get_available_models(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated = Depends(require_moderator),
):
    result = await db.execute(
        select(func.distinct(SentimentAnalysis.model_name), func.distinct(SentimentAnalysis.model_version))
    )
    models = [{"name": row[0], "version": row[1]} for row in result.all()]
    return {"models": models}
