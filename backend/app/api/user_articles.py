from datetime import datetime
from typing import Annotated, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import UserArticle, UserArticleStatus, UserArticleType, User, Category
from app.schemas import (
    UserArticleCreate,
    UserArticleUpdate,
    UserArticleResponse,
    UserArticleListResponse,
    UserArticleType as UserArticleTypeSchema,
    UserArticleStatus as UserArticleStatusSchema,
)
from app.api.auth import get_current_active_user

router = APIRouter(prefix="/user-articles", tags=["User Articles"])


@router.get("", response_model=UserArticleListResponse)
async def list_user_articles(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    status_filter: UserArticleStatus | None = Query(default=None, alias="status"),
    type_filter: UserArticleType | None = Query(default=None, alias="type"),
    category_id: int | None = Query(default=None),
    author_id: int | None = Query(default=None),
    search: str | None = Query(default=None, max_length=200),
    my_only: bool = Query(default=False),
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
):
    base_query = select(UserArticle)
    count_query = select(func.count(UserArticle.id))

    if my_only and current_user:
        base_query = base_query.where(UserArticle.author_id == current_user.id)
        count_query = count_query.where(UserArticle.author_id == current_user.id)

    if status_filter is not None:
        base_query = base_query.where(UserArticle.status == status_filter)
        count_query = count_query.where(UserArticle.status == status_filter)
    else:
        # Default to published for public view
        if not my_only:
            base_query = base_query.where(UserArticle.status == UserArticleStatus.APPROVED)
            count_query = count_query.where(UserArticle.status == UserArticleStatus.APPROVED)

    if type_filter is not None:
        base_query = base_query.where(UserArticle.type == type_filter)
        count_query = count_query.where(UserArticle.type == type_filter)

    if category_id is not None:
        base_query = base_query.where(UserArticle.category_id == category_id)
        count_query = count_query.where(UserArticle.category_id == category_id)

    if author_id is not None:
        base_query = base_query.where(UserArticle.author_id == author_id)
        count_query = count_query.where(UserArticle.author_id == author_id)

    if search:
        search_term = f"%{search}%"
        base_query = base_query.where(
            or_(
                UserArticle.title.ilike(search_term),
                UserArticle.content.ilike(search_term),
                UserArticle.summary.ilike(search_term),
            )
        )
        count_query = count_query.where(
            or_(
                UserArticle.title.ilike(search_term),
                UserArticle.content.ilike(search_term),
                UserArticle.summary.ilike(search_term),
            )
        )

    base_query = base_query.order_by(
        UserArticle.published_at.desc().nullslast(), UserArticle.created_at.desc()
    )
    base_query = base_query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()
    result = await db.execute(base_query)
    items = result.scalars().all()

    return UserArticleListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get("/{article_id}", response_model=UserArticleResponse)
async def get_user_article(
    article_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)] = None,
):
    result = await db.execute(select(UserArticle).where(UserArticle.id == article_id))
    article = result.scalar_one_or_none()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    # Check access: published articles are public, others only for author/moderator/admin
    if article.status != UserArticleStatus.APPROVED:
        if not current_user:
            raise HTTPException(status_code=404, detail="Article not found")
        if article.author_id != current_user.id:
            # Check if moderator or admin
            from app.models import Role
            role_result = await db.execute(select(Role).where(Role.id == current_user.role_id))
            role = role_result.scalar_one_or_none()
            if not role or role.name not in ("moderator", "admin"):
                raise HTTPException(status_code=404, detail="Article not found")

    return article


@router.post("", response_model=UserArticleResponse, status_code=status.HTTP_201_CREATED)
async def create_user_article(
    article_data: UserArticleCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    # Check if user can create articles (contributor, moderator, admin)
    from app.models import Role
    role_result = await db.execute(select(Role).where(Role.id == current_user.role_id))
    role = role_result.scalar_one_or_none()
    if not role or role.name not in ("contributor", "moderator", "admin"):
        raise HTTPException(status_code=403, detail="Not authorized to create articles")

    article = UserArticle(
        title=article_data.title,
        content=article_data.content,
        summary=article_data.summary,
        url=article_data.url,
        type=article_data.type,
        status=article_data.status,
        category_id=article_data.category_id,
        author_id=current_user.id,
        published_at=datetime.utcnow() if article_data.status == UserArticleStatus.APPROVED else None,
    )
    db.add(article)
    await db.commit()
    await db.refresh(article)
    return article


@router.put("/{article_id}", response_model=UserArticleResponse)
async def update_user_article(
    article_id: int,
    article_data: UserArticleUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    result = await db.execute(select(UserArticle).where(UserArticle.id == article_id))
    article = result.scalar_one_or_none()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    # Check authorization
    from app.models import Role
    role_result = await db.execute(select(Role).where(Role.id == current_user.role_id))
    role = role_result.scalar_one_or_none()

    is_author = article.author_id == current_user.id
    is_moderator = role and role.name in ("moderator", "admin")

    if not is_author and not is_moderator:
        raise HTTPException(status_code=403, detail="Not authorized to update this article")

    # Authors can only update draft/pending articles
    if is_author and not is_moderator and article.status not in (UserArticleStatus.DRAFT, UserArticleStatus.PENDING):
        raise HTTPException(status_code=403, detail="Cannot update published or rejected article")

    # Update fields
    dump = article_data.model_dump(exclude_unset=True)
    for field, value in dump.items():
        if field == "status" and value == UserArticleStatus.APPROVED and article.published_at is None:
            article.published_at = datetime.utcnow()
            article.moderator_id = current_user.id
            article.moderated_at = datetime.utcnow()
        elif field == "status" and value in (UserArticleStatus.REJECTED, UserArticleStatus.PENDING):
            article.moderator_id = current_user.id
            article.moderated_at = datetime.utcnow()
        setattr(article, field, value)

    await db.commit()
    await db.refresh(article)
    return article


@router.delete("/{article_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user_article(
    article_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    result = await db.execute(select(UserArticle).where(UserArticle.id == article_id))
    article = result.scalar_one_or_none()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    from app.models import Role
    role_result = await db.execute(select(Role).where(Role.id == current_user.role_id))
    role = role_result.scalar_one_or_none()

    is_author = article.author_id == current_user.id
    is_admin = role and role.name == "admin"

    if not is_author and not is_admin:
        raise HTTPException(status_code=403, detail="Not authorized to delete this article")

    # Soft delete
    article.deleted_at = datetime.utcnow()
    article.status = UserArticleStatus.REJECTED
    await db.commit()
    return None


@router.get("/me/articles", response_model=UserArticleListResponse)
async def get_my_articles(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    status_filter: UserArticleStatus | None = Query(default=None, alias="status"),
):
    base_query = select(UserArticle).where(UserArticle.author_id == current_user.id)
    count_query = select(func.count(UserArticle.id)).where(UserArticle.author_id == current_user.id)

    if status_filter is not None:
        base_query = base_query.where(UserArticle.status == status_filter)
        count_query = count_query.where(UserArticle.status == status_filter)

    base_query = base_query.order_by(UserArticle.created_at.desc())
    base_query = base_query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()
    result = await db.execute(base_query)
    items = result.scalars().all()

    return UserArticleListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )
