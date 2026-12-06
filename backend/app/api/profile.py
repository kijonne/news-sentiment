import os
import uuid
from datetime import datetime
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models import User, Role
from app.schemas import ProfileResponse, ProfileUpdate
from app.api.auth import get_current_active_user, revoke_all_user_tokens
from app.rate_limit import rate_limit

router = APIRouter(prefix="/api/profile", tags=["Profile"])

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads", "avatars")
os.makedirs(UPLOAD_DIR, exist_ok=True)

MAX_FILE_SIZE = 5 * 1024 * 1024
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
# Соответствие расширения реально определённому формату содержимого.
_EXT_TO_FORMAT = {
    ".jpg": "jpeg",
    ".jpeg": "jpeg",
    ".png": "png",
    ".webp": "webp",
}


def _detect_image_format(content: bytes) -> str | None:
    """Определяет реальный формат изображения по сигнатуре содержимого.

    Защита от подмены расширения/Content-Type: доверяем только magic bytes,
    а не имени файла или заголовку Content-Type (оба контролируются клиентом).
    """
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        # Минимальная проверка целостности PNG: наличие маркера конца.
        if b"IEND" not in content[-64:]:
            return None
        return "png"
    if content.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "webp"
    return None


def get_avatar_path(filename: str) -> str:
    return os.path.join(UPLOAD_DIR, filename)


def _build_profile_response(user: User) -> ProfileResponse:
    """Build ProfileResponse with role name from role_id."""
    role_name = "authorized"
    if user.role_rel:
        role_name = user.role_rel.name
    return ProfileResponse(
        id=user.id,
        name=user.name,
        email=user.email,
        avatarUrl=user.avatarUrl,
        role=role_name,
        createdAt=user.created_at,
    )


@router.get("", response_model=ProfileResponse)
async def get_profile(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    result = await db.execute(
        select(User)
        .options(selectinload(User.role_rel))
        .where(User.id == current_user.id)
    )
    user = result.scalar_one()
    return _build_profile_response(user)


@router.put("", response_model=ProfileResponse)
async def update_profile(
    profile_data: ProfileUpdate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    update_data = profile_data.model_dump(exclude_unset=True)

    # Проверяем занятость email до применения изменений, чтобы не получить
    # необработанную ошибку 500 из-за ограничения уникальности.
    new_email = update_data.get("email")
    if new_email is not None:
        existing = (
            await db.execute(
                select(User).where(User.email.ilike(new_email), User.id != current_user.id)
            )
        ).scalar_one_or_none()
        if existing is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    for field, value in update_data.items():
        if field in ("name", "email") and value is not None:
            setattr(current_user, "full_name" if field == "name" else field, value)

    current_user.updated_at = datetime.utcnow()
    db.add(current_user)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")
    
    result = await db.execute(
        select(User)
        .options(selectinload(User.role_rel))
        .where(User.id == current_user.id)
    )
    user = result.scalar_one()
    return _build_profile_response(user)


@router.post("/avatar", response_model=ProfileResponse, dependencies=[Depends(rate_limit("avatar", 10, 300))])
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

    # Проверяем размер ДО чтения содержимого в память (защита от DoS).
    declared_size = getattr(file, "size", None)
    if declared_size is not None and declared_size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="Размер файла не должен превышать 5 МБ.",
        )

    # Читаем чанками, не позволяя превысить лимит даже при неверном size.
    content = bytearray()
    while True:
        chunk = await file.read(64 * 1024)
        if not chunk:
            break
        content.extend(chunk)
        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400,
                detail="Размер файла не должен превышать 5 МБ.",
            )
    content = bytes(content)

    if not content:
        raise HTTPException(status_code=400, detail="Пустой файл.")

    # Проверяем реальный формат по содержимому, а не по расширению/Content-Type.
    detected = _detect_image_format(content)
    if detected is None:
        raise HTTPException(
            status_code=400,
            detail="Файл не является корректным изображением JPG, PNG или WebP.",
        )
    if _EXT_TO_FORMAT.get(file_ext) != detected:
        raise HTTPException(
            status_code=400,
            detail="Расширение файла не соответствует его содержимому.",
        )

    if current_user.avatar_url:
        try:
            old_path = get_avatar_path(current_user.avatar_url.split("/")[-1])
            if os.path.exists(old_path):
                os.remove(old_path)
        except Exception:
            pass

    # Имя генерируется на сервере (uuid) — path traversal невозможен.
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

    result = await db.execute(
        select(User)
        .options(selectinload(User.role_rel))
        .where(User.id == current_user.id)
    )
    user = result.scalar_one()
    return _build_profile_response(user)


@router.post("/2fa/toggle")
async def toggle_2fa(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
    enabled: bool = True,
):
    return {"two_factor_enabled": enabled, "message": "2FA preference saved"}


@router.get("/export")
async def export_data(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    from app.models import UserArticle, Comment, Like, Complaint
    from sqlalchemy import func
    
    articles_result = await db.execute(
        select(UserArticle).where(UserArticle.author_id == current_user.id)
    )
    articles = articles_result.scalars().all()
    
    comments_result = await db.execute(
        select(Comment).where(Comment.user_id == current_user.id)
    )
    comments = comments_result.scalars().all()
    
    likes_result = await db.execute(
        select(Like).where(Like.user_id == current_user.id)
    )
    likes = likes_result.scalars().all()
    
    return {
        "profile": {
            "id": current_user.id,
            "name": current_user.name,
            "email": current_user.email,
            "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
        },
        "articles": [
            {
                "id": a.id,
                "title": a.title,
                "status": a.status,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in articles
        ],
        "comments": [
            {
                "id": c.id,
                "content": c.content,
                "created_at": c.created_at.isoformat() if c.created_at else None,
            }
            for c in comments
        ],
        "likes_count": len(likes),
        "exported_at": datetime.utcnow().isoformat(),
    }


@router.delete("/account")
async def delete_account(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    # Деактивация аккаунта (без физического удаления связанных данных —
    # статьи, комментарии и жалобы остаются в БД).
    current_user.is_active = False
    current_user.updated_at = datetime.utcnow()
    db.add(current_user)
    # Деактивация завершает все активные сессии пользователя.
    await revoke_all_user_tokens(db, current_user.id)
    await db.commit()
    return {"message": "Account deactivated successfully"}
