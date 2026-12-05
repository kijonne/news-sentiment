from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Favorite, UserArticle, User, UserArticleStatus
from app.schemas import FavoriteCreate, FavoriteResponse, CommunityPostListResponse
from app.api.deps import require_authorized, get_user_with_role
from app.api.community import _serialize_posts

router = APIRouter(prefix="/favorites", tags=["Favorites"])


@router.post("", response_model=FavoriteResponse, status_code=status.HTTP_201_CREATED)
async def create_favorite(
    fav_data: FavoriteCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_authorized)],
):
    # Verify article exists and is published
    article_result = await db.execute(
        select(UserArticle).where(
            UserArticle.id == fav_data.user_article_id,
            UserArticle.status == UserArticleStatus.APPROVED,
            UserArticle.deleted_at.is_(None),
        )
    )
    article = article_result.scalar_one_or_none()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found or not published")

    # One favorite per user per article
    existing = await db.execute(
        select(Favorite).where(
            Favorite.user_id == current_user.id,
            Favorite.user_article_id == fav_data.user_article_id,
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Already in favorites")

    favorite = Favorite(
        user_id=current_user.id,
        user_article_id=fav_data.user_article_id,
    )
    db.add(favorite)
    await db.commit()
    await db.refresh(favorite)
    return favorite


@router.delete("/{article_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_favorite(
    article_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_authorized)],
):
    result = await db.execute(
        select(Favorite).where(
            Favorite.user_id == current_user.id,
            Favorite.user_article_id == article_id,
        )
    )
    favorite = result.scalar_one_or_none()
    if not favorite:
        raise HTTPException(status_code=404, detail="Favorite not found")

    await db.delete(favorite)
    await db.commit()
    return None


@router.get("/article/{article_id}/me")
async def get_my_favorite(
    article_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_authorized)],
):
    result = await db.execute(
        select(Favorite).where(
            Favorite.user_id == current_user.id,
            Favorite.user_article_id == article_id,
        )
    )
    favorite = result.scalar_one_or_none()
    return {"bookmarked": favorite is not None}


@router.get("/me", response_model=CommunityPostListResponse)
async def list_my_favorites(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_authorized)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    base_query = select(UserArticle).where(
        UserArticle.id.in_(
            select(Favorite.user_article_id).where(Favorite.user_id == current_user.id)
        ),
        UserArticle.deleted_at.is_(None),
    )
    count_query = select(func.count(UserArticle.id)).where(
        UserArticle.id.in_(
            select(Favorite.user_article_id).where(Favorite.user_id == current_user.id)
        ),
        UserArticle.deleted_at.is_(None),
    )

    base_query = base_query.order_by(UserArticle.created_at.desc())
    base_query = base_query.offset((page - 1) * page_size).limit(page_size)

    total = (await db.execute(count_query)).scalar_one()
    posts = (await db.execute(base_query)).scalars().all()

    items = await _serialize_posts(db, posts, current_user)
    return CommunityPostListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )