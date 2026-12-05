"""Shared pytest fixtures for backend API tests.

Tests run against a dedicated ``news_sentiment_test`` database so that the
development/production data in ``news_sentiment`` is never touched. The test
database is created once (see ``scripts/`` or manually) and only
``Base.metadata.create_all`` (checkfirst) is used, so repeated runs are safe.

The ASGI app is exercised through ``httpx.ASGITransport`` without running the
lifespan handler, therefore no scraper/scheduler/model download is triggered.
"""

import asyncio
import os
import uuid

# Must be set (forced) before importing app.config / app.database.
os.environ["DATABASE_URL"] = (
    "postgresql+asyncpg://postgres:postgres@postgres:5432/news_sentiment_test"
)
os.environ["DEBUG"] = "false"

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.database import AsyncSessionLocal, Base, engine, seed_initial_roles
from app.main import app
from app.models import Role, User
from app.api.auth import create_access_token, get_password_hash


@pytest.fixture(scope="session", autouse=True)
def _prepare_schema():
    """Create tables and seed system roles once per test session."""

    async def _setup():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        async with AsyncSessionLocal() as db:
            await seed_initial_roles(db)
        await engine.dispose()

    asyncio.run(_setup())
    yield


@pytest_asyncio.fixture(autouse=True)
async def _dispose_engine_after_test():
    """Dispose the global engine after each test to avoid cross-loop reuse."""
    yield
    await engine.dispose()


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def make_user():
    """Factory that persists a user with the given system role."""

    async def _make(role_name: str, email: str | None = None, password: str = "Password123") -> User:
        email = email or f"{uuid.uuid4().hex}@example.com"
        async with AsyncSessionLocal() as db:
            role = (
                await db.execute(select(Role).where(Role.name == role_name))
            ).scalar_one()
            user = User(
                email=email,
                hashed_password=get_password_hash(password),
                full_name=role_name.title(),
                role_id=role.id,
                is_active=True,
                privacy_policy_accepted=True,
                privacy_policy_version="1.0",
                terms_accepted=True,
                terms_version="1.0",
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
            return user

    return _make


def auth_headers(user: User) -> dict:
    token = create_access_token({"sub": user.email})
    return {"Authorization": f"Bearer {token}"}