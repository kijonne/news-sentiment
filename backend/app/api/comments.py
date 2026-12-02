from datetime import datetime
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Comment, UserArticle, User, UserArticleStatus
from app.schemas import CommentCreate, CommentUpdate, CommentResponse, CommentListResponse
from app.api.deps import require_authorized, get_user_with_role

router = APIRouter(prefix="/comments", tags=["Comments"])


@router.get("/article/{article_id}", response_model=CommentListResponse)
async def list_comments(
    article_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: Annotated[User, Depends(get_user_with_role)] = None,
):
    # Verify article exists and is accessible
    article_result = await db.execute(
        select(UserArticle).where(UserArticle.id == article_id, UserArticle.deleted_at.is_(None))
    )
    article = article_result.scalar_one_or_none()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found")

    # Check access to article
    if article.status != UserArticleStatus.APPROVED:
        if not current_user:
            raise HTTPException(status_code=404, detail="Article not found")
        if article.author_id != current_user.id:
            role_name = current_user.role_rel.name if current_user.role_rel else "authorized"
            if role_name not in ("moderator", "admin"):
                raise HTTPException(status_code=404, detail="Article not found")

    base_query = select(Comment).where(
        Comment.user_article_id == article_id,
        Comment.deleted_at.is_(None)
    )
    count_query = select(func.count(Comment.id)).where(
        Comment.user_article_id == article_id,
        Comment.deleted_at.is_(None)
    )

    base_query = base_query.order_by(Comment.created_at.asc())
    base_query = base_query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()
    result = await db.execute(base_query)
    items = result.scalars().all()

    return CommentListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.post("", response_model=CommentResponse, status_code=status.HTTP_201_CREATED)
async def create_comment(
    comment_data: CommentCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_authorized)],
):
    # Verify article exists and is published
    article_result = await db.execute(
        select(UserArticle).where(
            UserArticle.id == comment_data.user_article_id,
            UserArticle.status == UserArticleStatus.APPROVED,
            UserArticle.deleted_at.is_(None)
        )
    )
    article = article_result.scalar_one_or_none()
    if not article:
        raise HTTPException(status_code=404, detail="Article not found or not published")

    comment = Comment(
        user_id=current_user.id,
        user_article_id=comment_data.user_article_id,
        content=comment_data.content,
    )
    db.add(comment)
    await db.commit()
    await db.refresh(comment)
    return comment


@router.patch("/{comment_id}", response_model=CommentResponse)
async def update_comment(
    comment_id: int,
    comment_data: CommentUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_authorized)],
):
    result = await db.execute(select(Comment).where(Comment.id == comment_id))
    comment = result.scalar_one_or_none()
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")

    if comment.user_id != current_user.id:
        # Check if moderator/admin can delete any comment
        role_name = current_user.role_rel.name if current_user.role_rel else "authorized"
        if role_name not in ("moderator", "admin"):
            raise HTTPException(status_code=403, detail="Not authorized to update this comment")

    if comment_data.content is not None:
        comment.content = comment_data.content

    await db.commit()
    await db.refresh(comment)
    return comment


@router.delete("/{comment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_comment(
    comment_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_authorized)],
):
    result = await db.execute(select(Comment).where(Comment.id == comment_id))
    comment = result.scalar_one_or_none()
    if not comment:
        raise HTTPException(status_code=404, detail="Comment not found")

    role_name = current_user.role_rel.name if current_user.role_rel else "authorized"
    if comment.user_id != current_user.id and role_name not in ("moderator", "admin"):
        raise HTTPException(status_code=403, detail="Not authorized to delete this comment")

    # Soft delete
    comment.deleted_at = datetime.utcnow()
    await db.commit()
    return None