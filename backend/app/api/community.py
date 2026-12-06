from datetime import datetime
from typing import Annotated, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User, UserArticle, UserArticleStatus, UserArticleType, Like, Favorite
from app.schemas import (
    CommunityPostCreate,
    CommunityPostUpdate,
    CommunityPostModerate,
    CommunityPostResponse,
    CommunityPostListResponse,
)
from app.api.auth import get_current_active_user
from app.api.deps import require_contributor, require_roles, require_moderator, get_user_with_role
from app.rate_limit import rate_limit

router = APIRouter(prefix="/community", tags=["Community"])


async def _serialize_posts(db, posts, current_user):
    """Serialize posts, adding per-user is_liked / is_bookmarked flags."""
    ids = [p.id for p in posts]
    liked_ids = set()
    bookmarked_ids = set()
    if current_user and ids:
        liked_rows = await db.execute(
            select(Like.user_article_id).where(
                Like.user_id == current_user.id,
                Like.user_article_id.in_(ids),
            )
        )
        liked_ids = set(liked_rows.scalars().all())
        fav_rows = await db.execute(
            select(Favorite.user_article_id).where(
                Favorite.user_id == current_user.id,
                Favorite.user_article_id.in_(ids),
            )
        )
        bookmarked_ids = set(fav_rows.scalars().all())

    result = []
    for p in posts:
        item = CommunityPostResponse.model_validate(p)
        item.is_liked = p.id in liked_ids
        item.is_bookmarked = p.id in bookmarked_ids
        result.append(item)
    return result


@router.get("/posts", response_model=CommunityPostListResponse)
async def get_posts(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    status_filter: UserArticleStatus | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, max_length=200),
    author_only: bool = Query(default=False),
    current_user: Annotated[User, Depends(get_user_with_role)] = None,
):
    base_query = select(UserArticle).where(UserArticle.deleted_at.is_(None))
    count_query = select(func.count(UserArticle.id)).where(UserArticle.deleted_at.is_(None))

    # Non-approved statuses are only visible to moderators/admins.
    role_name = current_user.role_rel.name if (current_user and current_user.role_rel) else "authorized"
    is_moderator = role_name in ("moderator", "admin")

    if status_filter is not None:
        if status_filter != UserArticleStatus.APPROVED and not is_moderator:
            raise HTTPException(status_code=403, detail="Not authorized to view this status")
        base_query = base_query.where(UserArticle.status == status_filter)
        count_query = count_query.where(UserArticle.status == status_filter)
    else:
        base_query = base_query.where(UserArticle.status == UserArticleStatus.APPROVED)
        count_query = count_query.where(UserArticle.status == UserArticleStatus.APPROVED)

    if search:
        search_term = f"%{search}%"
        base_query = base_query.where(
            or_(UserArticle.title.ilike(search_term), UserArticle.content.ilike(search_term))
        )
        count_query = count_query.where(
            or_(UserArticle.title.ilike(search_term), UserArticle.content.ilike(search_term))
        )

    base_query = base_query.order_by(UserArticle.published_at.desc().nullslast(), UserArticle.created_at.desc())
    base_query = base_query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()
    result = await db.execute(base_query)
    posts = result.scalars().all()

    items = await _serialize_posts(db, posts, current_user)
    return CommunityPostListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get("/posts/moderated-by-me", response_model=CommunityPostListResponse)
async def get_posts_moderated_by_me(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_moderator)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
):
    """Posts approved by the current moderator."""
    base_query = select(UserArticle).where(
        UserArticle.deleted_at.is_(None),
        UserArticle.moderator_id == current_user.id,
        UserArticle.status == UserArticleStatus.APPROVED,
    )
    count_query = select(func.count(UserArticle.id)).where(
        UserArticle.deleted_at.is_(None),
        UserArticle.moderator_id == current_user.id,
        UserArticle.status == UserArticleStatus.APPROVED,
    )

    base_query = base_query.order_by(UserArticle.published_at.desc().nullslast(), UserArticle.created_at.desc())
    base_query = base_query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()
    result = await db.execute(base_query)
    posts = result.scalars().all()

    items = await _serialize_posts(db, posts, current_user)
    return CommunityPostListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.post("/posts/{post_id}/moderate", response_model=CommunityPostResponse)
async def moderate_post(
    post_id: int,
    data: CommunityPostModerate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_moderator)],
):
    """Approve or reject a community post. Moderators and admins only."""
    result = await db.execute(select(UserArticle).where(UserArticle.id == post_id, UserArticle.deleted_at.is_(None)))
    post = result.scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    if post.status != UserArticleStatus.PENDING:
        raise HTTPException(status_code=400, detail="Only posts awaiting moderation can be reviewed")

    now = datetime.utcnow()
    post.moderator_id = current_user.id
    post.moderated_at = now
    post.moderation_comment = data.comment

    if data.action == "approve":
        post.status = UserArticleStatus.APPROVED
        if post.published_at is None:
            post.published_at = now
    else:  # reject
        post.status = UserArticleStatus.REJECTED

    await db.commit()
    await db.refresh(post)
    return post


@router.get("/posts/{post_id}", response_model=CommunityPostResponse)
async def get_post(
    post_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_user_with_role)],
):
    result = await db.execute(select(UserArticle).where(UserArticle.id == post_id, UserArticle.deleted_at.is_(None)))
    post = result.scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    if post.status != UserArticleStatus.APPROVED:
        raise HTTPException(status_code=404, detail="Post not found")
    # Сериализуем тем же способом, что и список, чтобы is_liked/is_bookmarked
    # и likes_count/comments_count совпадали с лентой.
    items = await _serialize_posts(db, [post], current_user)
    return items[0]


@router.post("/posts", response_model=CommunityPostResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit("post-create", 10, 300))])
async def create_post(
    post_data: CommunityPostCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_roles(["contributor", "admin"]))],
):
    # Contributors and admins can create posts (moderators only review).
    # A contributor cannot bypass moderation by passing status=approved.
    role_name = current_user.role_rel.name if current_user.role_rel else "contributor"
    can_approve = role_name in ("moderator", "admin")
    status = post_data.status or UserArticleStatus.PENDING
    if not can_approve and status not in (UserArticleStatus.DRAFT, UserArticleStatus.PENDING):
        status = UserArticleStatus.PENDING
    is_moderated = can_approve and status in (UserArticleStatus.APPROVED, UserArticleStatus.REJECTED)

    post = UserArticle(
        title=post_data.title,
        summary=post_data.excerpt or (post_data.content[:200] if post_data.content else None),
        content=post_data.content,
        image_url=post_data.image_url,
        tags=post_data.tags,
        status=status,
        author_id=current_user.id,
        type=UserArticleType.ARTICLE,
        moderator_id=current_user.id if is_moderated else None,
        moderated_at=datetime.utcnow() if is_moderated else None,
        published_at=datetime.utcnow() if status == UserArticleStatus.APPROVED else None,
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
    current_user: Annotated[User, Depends(require_contributor)],
):
    result = await db.execute(select(UserArticle).where(UserArticle.id == post_id, UserArticle.deleted_at.is_(None)))
    post = result.scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")

    role_name = current_user.role_rel.name if current_user.role_rel else "contributor"
    is_moderator = role_name in ("moderator", "admin")
    if post.author_id != current_user.id and not is_moderator:
        raise HTTPException(status_code=403, detail="Not authorized to update this post")

    # Only moderators/admins may change the moderation status.
    if post_data.status is not None and not is_moderator:
        post_data.status = None

    if post_data.title is not None:
        post.title = post_data.title
    if post_data.excerpt is not None:
        post.summary = post_data.excerpt
    if post_data.content is not None:
        post.content = post_data.content
    if post_data.image_url is not None:
        post.image_url = post_data.image_url
    if post_data.tags is not None:
        post.tags = post_data.tags
    if post_data.status is not None:
        post.status = post_data.status
        if post_data.status == UserArticleStatus.APPROVED and post.published_at is None:
            post.published_at = datetime.utcnow()

    await db.commit()
    await db.refresh(post)
    return post


@router.delete("/posts/{post_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_post(
    post_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_contributor)],
):
    result = await db.execute(select(UserArticle).where(UserArticle.id == post_id, UserArticle.deleted_at.is_(None)))
    post = result.scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    role_name = current_user.role_rel.name if current_user.role_rel else "contributor"
    is_moderator = role_name in ("moderator", "admin")
    if post.author_id != current_user.id and not is_moderator:
        raise HTTPException(status_code=403, detail="Not authorized to delete this post")
    # Soft delete
    post.deleted_at = datetime.utcnow()
    post.status = UserArticleStatus.REJECTED
    await db.commit()
    return None


@router.get("/me/posts", response_model=CommunityPostListResponse)
async def get_my_posts(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_active_user)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    status_filter: UserArticleStatus | None = Query(default=None, alias="status"),
):
    base_query = select(UserArticle).where(UserArticle.author_id == current_user.id, UserArticle.deleted_at.is_(None))
    count_query = select(func.count(UserArticle.id)).where(UserArticle.author_id == current_user.id, UserArticle.deleted_at.is_(None))
    if status_filter is not None:
        base_query = base_query.where(UserArticle.status == status_filter)
        count_query = count_query.where(UserArticle.status == status_filter)

    base_query = base_query.order_by(UserArticle.created_at.desc())
    base_query = base_query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()
    result = await db.execute(base_query)
    posts = result.scalars().all()

    items = await _serialize_posts(db, posts, current_user)
    return CommunityPostListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )