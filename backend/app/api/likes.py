from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Like, UserArticle, User, UserArticleStatus
from app.schemas import LikeCreate, LikeResponse
from app.api.deps import require_authorized, get_user_with_role

router = APIRouter(prefix="/likes", tags=["Likes"])


@router.post("", response_model=LikeResponse, status_code=status.HTTP_201_CREATED)
async def create_like(
    like_data: LikeCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_authorized)],
):
    # Verify article exists and is published
    article_result = await db.execute(
        select(UserArticle).where(
            UserArticle.id == like_data.user_article_id,
            UserArticle.status == UserArticleStatus.APPROVED,
            UserArticle.deleted_at.is_(None)
        )
    )
    article = article_result.scalar_one_or_none()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found or not published")

    # Check if already liked
    existing = await db.execute(
        select(Like).where(
            Like.user_id == current_user.id,
            Like.user_article_id == like_data.user_article_id
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Already liked")

    like = Like(
        user_id=current_user.id,
        user_article_id=like_data.user_article_id,
    )
    db.add(like)
    await db.commit()
    return like


@router.delete("/{article_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_like(
    article_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_authorized)],
):
    result = await db.execute(
        select(Like).where(
            Like.user_id == current_user.id,
            Like.user_article_id == article_id
        )
    )
    like = result.scalar_one_or_none()
    if not like:
        raise HTTPException(status_code=404, detail="Like not found")

    await db.delete(like)
    await db.commit()
    return None


@router.get("/article/{article_id}/count")
async def get_like_count(
    article_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_user_with_role)] = None,
):
    result = await db.execute(
        select(func.count(Like.id)).where(Like.user_article_id == article_id)
    )
    count = result.scalar_one()
    return {"count": count}


@router.get("/article/{article_id}/me")
async def get_my_like(
    article_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_authorized)],
):
    result = await db.execute(
        select(Like).where(
            Like.user_id == current_user.id,
            Like.user_article_id == article_id
        )
    )
    like = result.scalar_one_or_none()
    return {"liked": like is not None}