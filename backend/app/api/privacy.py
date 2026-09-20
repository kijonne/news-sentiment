from datetime import datetime
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models import User, ConsentLog
from app.schemas import (
    ConsentStatusResponse,
    ConsentLogEntry,
    ConsentLogListResponse,
    TelegramConsentUpdate,
    ConsentWithdrawRequest,
)
from app.api.auth import get_current_active_user

router = APIRouter(prefix="/consent", tags=["Consent"])

settings = get_settings()


@router.get("/status", response_model=ConsentStatusResponse)
async def get_consent_status(
    current_user: Annotated[User, Depends(get_current_active_user)],
):
    return ConsentStatusResponse(
        privacy_policy={
            "accepted": current_user.privacy_policy_accepted,
            "version": current_user.privacy_policy_version or settings.CONSENT_PRIVACY_POLICY_VERSION,
            "accepted_at": (
                current_user.privacy_policy_accepted_at.isoformat()
                if current_user.privacy_policy_accepted_at
                else None
            ),
        },
        terms={
            "accepted": current_user.terms_accepted,
            "version": current_user.terms_version or settings.CONSENT_TERMS_VERSION,
            "accepted_at": (
                current_user.terms_accepted_at.isoformat()
                if current_user.terms_accepted_at
                else None
            ),
        },
        telegram_notifications=current_user.telegram_notifications_enabled,
    )


@router.put("/telegram", response_model=ConsentStatusResponse)
async def update_telegram_consent(
    body: TelegramConsentUpdate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    current_user.telegram_notifications_enabled = body.enabled
    await db.commit()

    consent_log = ConsentLog(
        user_id=current_user.id,
        consent_type="telegram_notifications",
        action="accepted" if body.enabled else "withdrawn",
        version=settings.CONSENT_PRIVACY_POLICY_VERSION,
    )
    db.add(consent_log)
    await db.commit()
    await db.refresh(current_user)

    return ConsentStatusResponse(
        privacy_policy={
            "accepted": current_user.privacy_policy_accepted,
            "version": current_user.privacy_policy_version or settings.CONSENT_PRIVACY_POLICY_VERSION,
            "accepted_at": (
                current_user.privacy_policy_accepted_at.isoformat()
                if current_user.privacy_policy_accepted_at
                else None
            ),
        },
        terms={
            "accepted": current_user.terms_accepted,
            "version": current_user.terms_version or settings.CONSENT_TERMS_VERSION,
            "accepted_at": (
                current_user.terms_accepted_at.isoformat()
                if current_user.terms_accepted_at
                else None
            ),
        },
        telegram_notifications=current_user.telegram_notifications_enabled,
    )


@router.put("/withdraw", response_model=ConsentStatusResponse)
async def withdraw_consent(
    body: ConsentWithdrawRequest,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    if body.consent_type not in ("privacy_policy", "terms"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Неверный тип согласия",
        )

    if body.consent_type == "privacy_policy":
        current_user.privacy_policy_accepted = False
        current_user.privacy_policy_version = ""
        current_user.privacy_policy_accepted_at = None
        action = "withdrawn"
    else:
        current_user.terms_accepted = False
        current_user.terms_version = ""
        current_user.terms_accepted_at = None
        action = "withdrawn"

    consent_log = ConsentLog(
        user_id=current_user.id,
        consent_type=body.consent_type,
        action=action,
        version="",
    )
    db.add(consent_log)
    await db.commit()
    await db.refresh(current_user)

    return ConsentStatusResponse(
        privacy_policy={
            "accepted": current_user.privacy_policy_accepted,
            "version": current_user.privacy_policy_version or settings.CONSENT_PRIVACY_POLICY_VERSION,
            "accepted_at": (
                current_user.privacy_policy_accepted_at.isoformat()
                if current_user.privacy_policy_accepted_at
                else None
            ),
        },
        terms={
            "accepted": current_user.terms_accepted,
            "version": current_user.terms_version or settings.CONSENT_TERMS_VERSION,
            "accepted_at": (
                current_user.terms_accepted_at.isoformat()
                if current_user.terms_accepted_at
                else None
            ),
        },
        telegram_notifications=current_user.telegram_notifications_enabled,
    )


@router.get("/logs", response_model=ConsentLogListResponse)
async def get_consent_logs(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    page: int = 1,
    page_size: int = 50,
):
    count_query = select(func.count(ConsentLog.id)).where(
        ConsentLog.user_id == current_user.id
    )
    total_result = await db.execute(count_query)
    total = total_result.scalar_one()

    query = (
        select(ConsentLog)
        .where(ConsentLog.user_id == current_user.id)
        .order_by(ConsentLog.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    result = await db.execute(query)
    items = result.scalars().all()

    return ConsentLogListResponse(
        items=[ConsentLogEntry.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


docs_router = APIRouter(tags=["Documents"])


@docs_router.get("/privacy")
async def get_privacy_policy():
    return {
        "title": "Политика обработки персональных данных",
        "version": settings.CONSENT_PRIVACY_POLICY_VERSION,
        "updated_at": "2026-09-19",
        "content_url": "/privacy",
    }


@docs_router.get("/terms")
async def get_terms():
    return {
        "title": "Пользовательское соглашение",
        "version": settings.CONSENT_TERMS_VERSION,
        "updated_at": "2026-09-19",
        "content_url": "/terms",
    }


router.include_router(docs_router)
