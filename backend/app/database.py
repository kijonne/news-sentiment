from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase
from app.config import get_settings

settings = get_settings()

# SQL echo включается только при DEBUG (в production DEBUG=false → echo выключен).
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
    pool_recycle=1800,
)

AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    pass


# System RBAC roles that must always exist. Order matters: on a fresh database
# the autoincrement ids are assigned in this order (authorized becomes id=2,
# which register() relies on as a fallback).
SYSTEM_ROLE_NAMES = [
    "unauthorized",
    "authorized",
    "contributor",
    "moderator",
    "admin",
]


async def seed_initial_roles(db: AsyncSession) -> int:
    """Idempotently seed the system RBAC roles.

    Safe to call on every startup: existing roles are detected by name and
    skipped, so repeated runs never create duplicates. Returns the number of
    roles that were added.
    """
    from sqlalchemy import select

    from app.models import Role

    result = await db.execute(select(Role))
    existing_names = {role.name for role in result.scalars().all()}

    added = 0
    for name in SYSTEM_ROLE_NAMES:
        if name in existing_names:
            continue
        db.add(Role(name=name))
        added += 1

    if added:
        await db.commit()
    return added


async def get_db() -> AsyncSession:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db() -> None:
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db() -> None:
    await engine.dispose()