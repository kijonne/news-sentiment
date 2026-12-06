from datetime import datetime
from typing import Annotated, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Complaint, ComplaintStatus, Article, UserArticle, User, UserArticleStatus
from app.schemas import ComplaintCreate, ComplaintUpdate, ComplaintResponse, ComplaintListResponse
from app.api.deps import require_authorized, require_moderator, require_admin, get_user_with_role
from app.rate_limit import rate_limit

router = APIRouter(prefix="/complaints", tags=["Complaints"])


@router.get("", response_model=ComplaintListResponse)
async def list_complaints(
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    status_filter: ComplaintStatus | None = Query(default=None, alias="status"),
    current_user: Annotated[User, Depends(get_user_with_role)] = None,
):
    if not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")

    role_name = current_user.role_rel.name if current_user.role_rel else "authorized"
    is_moderator = role_name in ("moderator", "admin")

    base_query = select(Complaint)
    count_query = select(func.count(Complaint.id))

    if not is_moderator:
        # Regular users see only their own complaints
        base_query = base_query.where(Complaint.user_id == current_user.id)
        count_query = count_query.where(Complaint.user_id == current_user.id)

    if status_filter is not None:
        base_query = base_query.where(Complaint.status == status_filter)
        count_query = count_query.where(Complaint.status == status_filter)

    base_query = base_query.order_by(Complaint.created_at.desc())
    base_query = base_query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()
    result = await db.execute(base_query)
    items = result.scalars().all()

    return ComplaintListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get("/{complaint_id}", response_model=ComplaintResponse)
async def get_complaint(
    complaint_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_authorized)],
):
    result = await db.execute(select(Complaint).where(Complaint.id == complaint_id))
    complaint = result.scalar_one_or_none()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")

    role_name = current_user.role_rel.name if current_user.role_rel else "authorized"
    is_moderator = role_name in ("moderator", "admin")

    if not is_moderator and complaint.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to view this complaint")

    return complaint


@router.post("", response_model=ComplaintResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit("complaint-create", 10, 300))])
async def create_complaint(
    complaint_data: ComplaintCreate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_authorized)],
):
    # Validate target exists
    if complaint_data.article_id:
        target = await db.execute(select(Article).where(Article.id == complaint_data.article_id))
        if not target.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="Article not found")
    elif complaint_data.user_article_id:
        target = await db.execute(
            select(UserArticle).where(
                UserArticle.id == complaint_data.user_article_id,
                UserArticle.status == UserArticleStatus.APPROVED,
                UserArticle.deleted_at.is_(None)
            )
        )
        if not target.scalar_one_or_none():
            raise HTTPException(status_code=404, detail="User article not found or not published")
    else:
        raise HTTPException(status_code=400, detail="Either article_id or user_article_id must be provided")

    complaint = Complaint(
        user_id=current_user.id,
        article_id=complaint_data.article_id,
        user_article_id=complaint_data.user_article_id,
        reason=complaint_data.reason,
    )
    db.add(complaint)
    await db.commit()
    await db.refresh(complaint)
    return complaint


@router.patch("/{complaint_id}", response_model=ComplaintResponse)
async def update_complaint(
    complaint_id: int,
    complaint_data: ComplaintUpdate,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_moderator)],
):
    result = await db.execute(select(Complaint).where(Complaint.id == complaint_id))
    complaint = result.scalar_one_or_none()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")

    dump = complaint_data.model_dump(exclude_unset=True)
    for field, value in dump.items():
        setattr(complaint, field, value)

    if complaint_data.status in (ComplaintStatus.ACCEPTED, ComplaintStatus.REJECTED):
        complaint.moderator_id = current_user.id
        complaint.resolved_at = datetime.utcnow()

    # Принятие жалобы удаляет публикацию, на которую она подана.
    if complaint_data.status == ComplaintStatus.ACCEPTED and complaint.user_article_id:
        target = await db.execute(
            select(UserArticle).where(
                UserArticle.id == complaint.user_article_id,
                UserArticle.deleted_at.is_(None),
            )
        )
        target_article = target.scalar_one_or_none()
        if target_article:
            target_article.deleted_at = datetime.utcnow()
            target_article.status = UserArticleStatus.REJECTED

    await db.commit()
    await db.refresh(complaint)
    return complaint


@router.delete("/{complaint_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_complaint(
    complaint_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated[User, Depends(require_authorized)],
):
    result = await db.execute(select(Complaint).where(Complaint.id == complaint_id))
    complaint = result.scalar_one_or_none()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")

    role_name = current_user.role_rel.name if current_user.role_rel else "authorized"
    is_admin = role_name == "admin"

    if not is_admin and complaint.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not authorized to delete this complaint")

    await db.delete(complaint)
    await db.commit()
    return None