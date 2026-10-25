from datetime import datetime
from typing import Annotated, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import CommunityPost, PostStatus, User
from app.schemas import (
    CommunityPostCreate,
    CommunityPostUpdate,
    CommunityPostResponse,
    CommunityPostListResponse,
)
from app.api.auth import get_current_active_user

router = APIRouter(prefix="/community", tags=["Community"])


@router.get("/posts", response_model=CommunityPostListResponse)
async def get_posts(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    status_filter: PostStatus | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, max_length=200),
    author_only: bool = Query(default=False),
):
    try:
        current_user = await get_current_active_user.__wrapped__ if False else None  # placeholder
    except Exception:
        pass

    base_query = select(CommunityPost)
    count_query = select(func.count(CommunityPost.id))

    if status_filter is not None:
        base_query = base_query.where(CommunityPost.status == status_filter)
        count_query = count_query.where(CommunityPost.status == status_filter)
    else:
        base_query = base_query.where(CommunityPost.status == PostStatus.PUBLISHED)
        count_query = count_query.where(CommunityPost.status == PostStatus.PUBLISHED)

    if search:
        search_term = f"%{search}%"
        base_query = base_query.where(
            or_(CommunityPost.title.ilike(search_term), CommunityPost.content.ilike(search_term))
        )
        count_query = count_query.where(
            or_(CommunityPost.title.ilike(search_term), CommunityPost.content.ilike(search_term))
        )

    base_query = base_query.order_by(CommunityPost.published_at.desc().nullslast(), CommunityPost.created_at.desc())
    base_query = base_query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()
    result = await db.execute(base_query)
    posts = result.scalars().all()

    return CommunityPostListResponse(
        items=posts,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get("/posts/{post_id}", response_model=CommunityPostResponse)
async def get_post(post_id: int, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(CommunityPost).where(CommunityPost.id == post_id))
    post = result.scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.status != PostStatus.PUBLISHED:
        raise HTTPException(status_code=404, detail="Post not found")
    return post


@router.post("/posts", response_model=CommunityPostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    post_data: CommunityPostCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    post = CommunityPost(
        title=post_data.title,
        excerpt=post_data.excerpt or (post_data.content[:200] if post_data.content else None),
        content=post_data.content,
        image_url=post_data.image_url,
        tags=post_data.tags,
        status=post_data.status or PostStatus.PENDING,
        author_id=current_user.id,
        published_at=datetime.utcnow() if (post_data.status == PostStatus.PUBLISHED) else None,
    )
    db.add(post)
    await db.commit()
    await db.refresh(post)
    return post


@router.put("/posts/{post_id}", response_model=CommunityPostResponse)
async def update_post(
    post_id: int,
    post_data: CommunityPostUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    result = await db.execute(select(CommunityPost).where(CommunityPost.id == post_id))
    post = result.scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.author_id != current_user.id and not getattr(current_user, "is_superuser", False):
        raise HTTPException(status_code=403, detail="Not authorized to update this post")

    if post_data.title is not None:
        post.title = post_data.title
    if post_data.excerpt is not None:
        post.excerpt = post_data.excerpt
    if post_data.content is not None:
        post.content = post_data.content
    if post_data.image_url is not None:
        post.image_url = post_data.image_url
    if post_data.tags is not None:
        post.tags = post_data.tags
    if post_data.status is not None:
        post.status = post_data.status
        if post_data.status == PostStatus.PUBLISHED and post.published_at is None:
            post.published_at = datetime.utcnow()

    await db.commit()
    await db.refresh(post)
    return post


@router.delete("/posts/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    post_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    result = await db.execute(select(CommunityPost).where(CommunityPost.id == post_id))
    post = result.scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.author_id != current_user.id and not getattr(current_user, "is_superuser", False):
        raise HTTPException(status_code=403, detail="Not authorized to delete this post")
    await db.delete(post)
    await db.commit()
    return None


@router.get("/me/posts", response_model=CommunityPostListResponse)
async def get_my_posts(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    status_filter: PostStatus | None = Query(default=None, alias="status"),
):
    base_query = select(CommunityPost).where(CommunityPost.author_id == current_user.id)
    count_query = select(func.count(CommunityPost.id)).where(CommunityPost.author_id == current_user.id)
    if status_filter is not None:
        base_query = base_query.where(CommunityPost.status == status_filter)
        count_query = count_query.where(CommunityPost.status == status_filter)

    base_query = base_query.order_by(CommunityPost.created_at.desc())
    base_query = base_query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()
    result = await db.execute(base_query)
    posts = result.scalars().all()

    return CommunityPostListResponse(
        items=posts,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )
