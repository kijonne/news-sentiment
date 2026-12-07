from datetime import datetime, timedelta, timezone
from typing import Annotated
import hashlib
import logging
import secrets
import uuid
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models import User, ConsentLog, Role, RefreshToken
from app.schemas import Token, TokenData, UserCreate, UserResponse, UserUpdate, PasswordChange
from app.rate_limit import rate_limit

router = APIRouter(prefix="/auth", tags=["Authentication"])

settings = get_settings()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

logger = logging.getLogger(__name__)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    now = datetime.now(timezone.utc)
    to_encode.update(
        {
            "exp": expire,
            "iat": now,
            "jti": uuid.uuid4().hex,
            "typ": "access",
        }
    )
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


# ---------------------------------------------------------------------------
# Refresh token helpers (непрозрачный токен + серверный хеш + cookie/CSRF)
# ---------------------------------------------------------------------------

def generate_refresh_token() -> str:
    """Криптографически стойкий непрозрачный refresh-токен."""
    return secrets.token_urlsafe(64)


def hash_refresh_token(token: str) -> str:
    """SHA-256 хеш токена (в БД хранится только он)."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _cookie_secure() -> bool:
    return settings.COOKIE_SECURE or settings.ENVIRONMENT == "production"


def set_refresh_cookies(response: Response, refresh_token: str, csrf_token: str) -> None:
    """Устанавливает HttpOnly refresh-cookie и (не HttpOnly) CSRF-cookie."""
    max_age = settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60 * 60
    response.set_cookie(
        key=settings.REFRESH_COOKIE_NAME,
        value=refresh_token,
        max_age=max_age,
        path=settings.REFRESH_COOKIE_PATH,
        httponly=True,
        secure=_cookie_secure(),
        samesite="lax",
    )
    # CSRF-cookie читается JS и дублируется в заголовке (double-submit).
    # Path="/" — чтобы cookie была видна document.cookie на всех маршрутах SPA
    # (иначе refresh с /api/auth/refresh падает с 403 при восстановлении сессии).
    response.set_cookie(
        key=settings.CSRF_COOKIE_NAME,
        value=csrf_token,
        max_age=max_age,
        path="/",
        httponly=False,
        secure=_cookie_secure(),
        samesite="lax",
    )


def clear_refresh_cookies(response: Response) -> None:
    response.delete_cookie(
        key=settings.REFRESH_COOKIE_NAME, path=settings.REFRESH_COOKIE_PATH
    )
    response.delete_cookie(
        key=settings.CSRF_COOKIE_NAME, path="/"
    )


def verify_csrf(request: Request) -> None:
    """CSRF-защита для cookie-аутентифицируемых операций.

    1) Origin (если присутствует) должен быть в CORS allowlist.
    2) Double-submit: заголовок X-CSRF-Token должен совпасть с CSRF-cookie.
    """
    origin = request.headers.get("origin")
    if origin and origin not in settings.CORS_ORIGINS:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Bad origin")

    cookie_csrf = request.cookies.get(settings.CSRF_COOKIE_NAME)
    header_csrf = request.headers.get("x-csrf-token")
    if not cookie_csrf or not header_csrf or cookie_csrf != header_csrf:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="CSRF token missing")


async def _issue_refresh_token(db: AsyncSession, user: User, family_id: str | None = None) -> str:
    """Создаёт refresh-токен и его серверную запись. Возвращает открытый токен."""
    token = generate_refresh_token()
    now = datetime.now(timezone.utc)
    row = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(token),
        family_id=family_id or uuid.uuid4().hex,
        expires_at=now + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(row)
    await db.flush()
    return token


async def revoke_all_user_tokens(db: AsyncSession, user_id: int) -> None:
    """Отзывает все активные сессии пользователя (logout-all / смена пароля)."""
    now = datetime.now(timezone.utc)
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now)
    )


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        email: str = payload.get("sub")
        # Принимаем только access-токены новой схемы. Старые 30-дневные JWT
        # (без typ) больше не действительны → однократный повторный вход.
        if email is None or payload.get("typ") != "access":
            raise credentials_exception
        token_data = TokenData(email=email)
    except JWTError:
        raise credentials_exception

    result = await db.execute(select(User).where(User.email.ilike(token_data.email)))
    user = result.scalar_one_or_none()
    if user is None:
        raise credentials_exception
    return user


async def get_current_active_user(
    current_user: Annotated[User, Depends(get_current_user)],
) -> User:
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(rate_limit("register", 5, 300))])
async def register(user_data: UserCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    try:
        email_lower = user_data.email.strip().lower()
        result = await db.execute(select(User).where(User.email == email_lower))
        if result.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="Email already registered")

        if not user_data.privacy_policy_accepted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Необходимо согласиться с Политикой конфиденциальности",
            )

        if not user_data.terms_accepted:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Необходимо принять Пользовательское соглашение",
            )

        if user_data.privacy_policy_version != settings.CONSENT_PRIVACY_POLICY_VERSION:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Неверная версия Политики конфиденциальности. Текущая версия: {settings.CONSENT_PRIVACY_POLICY_VERSION}",
            )

        if user_data.terms_version != settings.CONSENT_TERMS_VERSION:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Неверная версия Пользовательского соглашения. Текущая версия: {settings.CONSENT_TERMS_VERSION}",
            )

        hashed_password = get_password_hash(user_data.password)
        now = datetime.utcnow()
        
        # Default role: authorized (look up by name, fall back to id=2 for
        # databases created by older migrations).
        default_role = await db.execute(select(Role).where(Role.name == "authorized"))
        role = default_role.scalar_one_or_none()
        if role is None:
            default_role = await db.execute(select(Role).where(Role.id == 2))
            role = default_role.scalar_one_or_none()
        if not role:
            raise HTTPException(status_code=500, detail="Default role not configured")

        user = User(
            email=email_lower,
            hashed_password=hashed_password,
            full_name=user_data.full_name,
            role_id=role.id,
            privacy_policy_accepted=True,
            privacy_policy_version=user_data.privacy_policy_version,
            privacy_policy_accepted_at=now,
            terms_accepted=True,
            terms_version=user_data.terms_version,
            terms_accepted_at=now,
        )
        db.add(user)
        await db.flush()

        consent_log_1 = ConsentLog(
            user_id=user.id,
            consent_type="privacy_policy",
            action="accepted",
            version=user_data.privacy_policy_version,
        )
        consent_log_2 = ConsentLog(
            user_id=user.id,
            consent_type="terms",
            action="accepted",
            version=user_data.terms_version,
        )
        db.add(consent_log_1)
        db.add(consent_log_2)

        await db.commit()
        await db.refresh(user)
        return user
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"КРИТИЧЕСКАЯ ОШИБКА РЕГИСТРАЦИИ: {str(e)}", exc_info=True)
        raise HTTPException(status_code=400, detail="Не удалось завершить регистрацию. Попробуйте позже.")


@router.post("/login", response_model=Token, dependencies=[Depends(rate_limit("login", 10, 60))])
async def login(
    request: Request,
    response: Response,
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    try:
        email = form_data.username.strip().lower()
        result = await db.execute(select(User).where(User.email == email))
        user = result.scalar_one_or_none()

        if not user or not verify_password(form_data.password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if not user.is_active:
            raise HTTPException(status_code=400, detail="Inactive user")

        # Update last_login_at
        user.last_login_at = datetime.now(timezone.utc)

        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user.email}, expires_delta=access_token_expires
        )

        # Новая сессия: refresh-токен (хеш в БД) + HttpOnly cookie + CSRF-cookie.
        refresh_token = await _issue_refresh_token(db, user)
        csrf_token = secrets.token_urlsafe(32)
        set_refresh_cookies(response, refresh_token, csrf_token)

        await db.commit()

        return {"access_token": access_token, "token_type": "bearer"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"КРИТИЧЕСКАЯ ОШИБКА АВТОРИЗАЦИИ: {str(e)}", exc_info=True)
        raise HTTPException(status_code=400, detail="Не удалось выполнить вход. Попробуйте позже.")


@router.post("/refresh", response_model=Token)
async def refresh_tokens(
    request: Request,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Ротация refresh-токена. Атомарно, с защитой от повторного использования."""
    verify_csrf(request)

    token = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing refresh token")

    now = datetime.now(timezone.utc)
    result = await db.execute(
        select(RefreshToken)
        .where(RefreshToken.token_hash == hash_refresh_token(token))
        .with_for_update()
    )
    row = result.scalar_one_or_none()

    if row is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token")

    # Повторное использование уже ротированного токена → отзыв всей цепочки.
    if row.revoked_at is not None:
        if row.replaced_by is not None:
            await db.execute(
                update(RefreshToken)
                .where(RefreshToken.family_id == row.family_id, RefreshToken.revoked_at.is_(None))
                .values(revoked_at=now)
            )
            await db.commit()
            logger.warning("Refresh token reuse detected; family revoked")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token revoked")

    if row.expires_at <= now:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token expired")

    user = (
        await db.execute(select(User).where(User.id == row.user_id))
    ).scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Inactive user")

    # Ротация: новый refresh-токен, старый → revoked + replaced_by.
    new_refresh = await _issue_refresh_token(db, user, family_id=row.family_id)
    new_row = (
        await db.execute(
            select(RefreshToken).where(
                RefreshToken.user_id == user.id,
                RefreshToken.token_hash == hash_refresh_token(new_refresh),
            )
        )
    ).scalar_one()
    row.revoked_at = now
    row.replaced_by = new_row.id
    row.last_used_at = now

    csrf_token = secrets.token_urlsafe(32)
    set_refresh_cookies(response, new_refresh, csrf_token)

    access_token = create_access_token(
        data={"sub": user.email},
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    await db.commit()
    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/logout")
async def logout(
    request: Request,
    response: Response,
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Отзыв текущей сессии + удаление cookie."""
    verify_csrf(request)
    token = request.cookies.get(settings.REFRESH_COOKIE_NAME)
    if token:
        now = datetime.now(timezone.utc)
        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.token_hash == hash_refresh_token(token))
            .values(revoked_at=now)
        )
        await db.commit()
    clear_refresh_cookies(response)
    return {"message": "Logged out"}


@router.post("/logout-all")
async def logout_all(
    request: Request,
    response: Response,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    """Отзыв всех сессий пользователя."""
    verify_csrf(request)
    await revoke_all_user_tokens(db, current_user.id)
    await db.commit()
    clear_refresh_cookies(response)
    return {"message": "Logged out from all sessions"}


@router.get("/me", response_model=UserResponse)
async def read_users_me(current_user: Annotated[User, Depends(get_current_active_user)]):
    return current_user


@router.patch("/me", response_model=UserResponse)
async def update_user_me(
    user_update: UserUpdate,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    update_data = user_update.model_dump(exclude_unset=True)
    # Разрешаем менять только безопасные поля; защищённые (is_active, role_id и т.п.)
    # не должны изменяться через пользовательский PATCH /auth/me.
    allowed_fields = {"full_name"}
    for field, value in update_data.items():
        if field in allowed_fields and value is not None:
            setattr(current_user, field, value)
    await db.commit()
    await db.refresh(current_user)
    return current_user


@router.post("/change-password", response_model=Token)
async def change_password(
    password_data: PasswordChange,
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
):
    if not verify_password(password_data.old_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Неверный текущий пароль",
        )

    current_user.hashed_password = get_password_hash(password_data.new_password)
    current_user.password_changed_at = datetime.utcnow()
    await db.commit()
    await db.refresh(current_user)
    return {"access_token": "", "token_type": "bearer"}
