import os
import uuid
from datetime import datetime
from typing import Annotated
import fastapi
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Request
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User, UserRole
from app.schemas import ProfileResponse, ProfileUpdate
from app.api.auth import get_current_active_user

router = APIRouter(prefix="/api/profile", tags=["Profile"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads", "avatars")
os.makedirs(UPLOAD_DIR, exist_ok=True)

MAX_FILE_SIZE = 5 * 1024 * 1024
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def get_avatar_path(filename: str) -> str:
    return os.path.join(UPLOAD_DIR, filename)


@router.get("", response_model=ProfileResponse)
async def get_profile(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    return ProfileResponse(
        id=current_user.id,
        name=current_user.name,
        email=current_user.email,
        avatarUrl=current_user.avatarUrl,
        role=current_user.role,
        createdAt=current_user.created_at,
    )


@router.put("", response_model=ProfileResponse)
async def update_profile(
    profile_data: ProfileUpdate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    update_data = profile_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        if field in ("name", "email") and value is not None:
            setattr(current_user, "full_name" if field == "name" else field, value)

    current_user.updated_at = datetime.utcnow()
    db.add(current_user)
    await db.commit()
    await db.refresh(current_user)

    return ProfileResponse(
        id=current_user.id,
        name=current_user.name,
        email=current_user.email,
        avatarUrl=current_user.avatarUrl,
        role=current_user.role,
    )


@router.post("/avatar", response_model=ProfileResponse)
async def upload_avatar(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    file: UploadFile = File(...),
):
    filename = file.filename or ""
    file_ext = os.path.splitext(filename)[1].lower()

    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Неподдерживаемый формат файла. Используйте JPG, PNG или WebP.",
        )

    if file.content_type and file.content_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Неподдерживаемый MIME-тип. Используйте image/jpeg, image/png или image/webp.",
        )

    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="Размер файла не должен превышать 5 МБ.",
        )

    if current_user.avatar_url:
        try:
            old_path = get_avatar_path(current_user.avatar_url.split("/")[-1])
            if os.path.exists(old_path):
                os.remove(old_path)
        except Exception:
            pass

    new_filename = f"user_{current_user.id}_{uuid.uuid4().hex}{file_ext}"
    file_path = get_avatar_path(new_filename)

    try:
        with open(file_path, "wb") as f:
            f.write(content)
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Ошибка сохранения файла.",
        )

    avatar_url = f"/uploads/avatars/{new_filename}"
    current_user.avatar_url = avatar_url
    current_user.updated_at = datetime.utcnow()
    db.add(current_user)
    await db.commit()
    await db.refresh(current_user)

    return ProfileResponse(
        id=current_user.id,
        name=current_user.name,
        email=current_user.email,
        avatarUrl=current_user.avatarUrl,
        role=current_user.role,
    )
