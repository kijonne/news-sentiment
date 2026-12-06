from typing import Annotated
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import ScrapingLog, NewsSource
from app.schemas import ScrapingLogResponse, ScrapingLogListResponse
from app.api.deps import require_moderator

router = APIRouter(prefix="/scraping-logs", tags=["Scraping Logs"])


@router.get("", response_model=ScrapingLogListResponse)
async def list_scraping_logs(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated = Depends(require_moderator),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    source_id: int | None = Query(default=None),
    status: str | None = Query(default=None),
):
    base_query = select(ScrapingLog)
    count_query = select(func.count(ScrapingLog.id))

    if source_id is not None:
        base_query = base_query.where(ScrapingLog.source_id == source_id)
        count_query = count_query.where(ScrapingLog.source_id == source_id)

    if status is not None:
        base_query = base_query.where(ScrapingLog.status == status)
        count_query = count_query.where(ScrapingLog.status == status)

    base_query = base_query.order_by(ScrapingLog.started_at.desc())
    base_query = base_query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar_one()
    result = await db.execute(base_query)
    items = result.scalars().all()

    return ScrapingLogListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get("/{log_id}", response_model=ScrapingLogResponse)
async def get_scraping_log(
    log_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated = Depends(require_moderator),
):
    result = await db.execute(select(ScrapingLog).where(ScrapingLog.id == log_id))
    log = result.scalar_one_or_none()
    if not log:
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Scraping log not found")
    return log


@router.get("/source/{source_id}/latest", response_model=ScrapingLogResponse | None)
async def get_latest_scraping_log_for_source(
    source_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated = Depends(require_moderator),
):
    # Verify source exists
    source_result = await db.execute(select(NewsSource).where(NewsSource.id == source_id))
    if not source_result.scalar_one_or_none():
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Source not found")

    result = await db.execute(
        select(ScrapingLog)
        .where(ScrapingLog.source_id == source_id)
        .order_by(ScrapingLog.started_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()
