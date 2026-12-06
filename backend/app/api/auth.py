from datetime import datetime, timedelta
from typing import Annotated
import logging
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models import User, ConsentLog, Role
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
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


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
        if email is None:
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
        user.last_login_at = datetime.utcnow()
        
        access_token_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user.email}, expires_delta=access_token_expires
        )
        
        await db.commit()
        
        return {"access_token": access_token, "token_type": "bearer"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"КРИТИЧЕСКАЯ ОШИБКА АВТОРИЗАЦИИ: {str(e)}", exc_info=True)
        raise HTTPException(status_code=400, detail="Не удалось выполнить вход. Попробуйте позже.")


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
