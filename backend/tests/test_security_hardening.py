"""Регрессионные тесты безопасности (Stage 1: P0 + P1).

Покрывают:
- S-01: защита /scraper/run и /scraper/status;
- S-08: запрет mass-assignment is_active через PATCH /auth/me;
- S-05: rate limiting на /auth/login (429);
- S-07: валидация аватара (поддельное расширение, превышение размера);
- S-12: валидация схемы URL у источников (javascript:/data: отклоняются).
"""

import base64
import uuid

import pytest
from sqlalchemy import select

from app.api.auth import create_access_token
from app.database import AsyncSessionLocal
from app.models import User
from app.validation import is_valid_http_url


def auth_headers(user: User) -> dict:
    return {"Authorization": f"Bearer {create_access_token({'sub': user.email})}"}

# Валидный 1x1 PNG.
_PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
    "+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


# ---------------------------------------------------------------------------
# S-12: unit-тест валидатора URL
# ---------------------------------------------------------------------------


def test_is_valid_http_url():
    assert is_valid_http_url("https://example.com/rss")
    assert is_valid_http_url("http://example.com")
    assert not is_valid_http_url("javascript:alert(1)")
    assert not is_valid_http_url("data:text/html,<script>")
    assert not is_valid_http_url("file:///etc/passwd")
    assert not is_valid_http_url("/relative/path")
    assert not is_valid_http_url("")
    assert not is_valid_http_url(None)


# ---------------------------------------------------------------------------
# S-01: защита скрапера
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_scraper_requires_auth(client, make_user):
    # Без токена.
    r = await client.post("/scraper/run")
    assert r.status_code == 401
    r = await client.get("/scraper/status")
    assert r.status_code == 401

    # Обычный пользователь — недостаточно прав.
    user = await make_user("authorized")
    r = await client.post("/scraper/run", headers=auth_headers(user))
    assert r.status_code == 403
    r = await client.get("/scraper/status", headers=auth_headers(user))
    assert r.status_code == 403

    # Модератор — статус доступен.
    moderator = await make_user("moderator")
    r = await client.get("/scraper/status", headers=auth_headers(moderator))
    assert r.status_code == 200

    # Администратор — запуск доступен (в тестовой БД источников нет → быстро).
    admin = await make_user("admin")
    r = await client.post("/scraper/run", headers=auth_headers(admin))
    assert r.status_code == 200
    assert r.json().get("status") in ("completed", "already_running")


# ---------------------------------------------------------------------------
# S-08: mass assignment is_active
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_patch_me_cannot_change_is_active(client, make_user):
    user = await make_user("authorized")
    r = await client.patch(
        "/api/auth/me",
        json={"is_active": False, "full_name": "Новое Имя"},
        headers=auth_headers(user),
    )
    assert r.status_code == 200

    async with AsyncSessionLocal() as db:
        refreshed = (
            await db.execute(select(User).where(User.id == user.id))
        ).scalar_one()
        assert refreshed.is_active is True, "is_active не должен меняться через PATCH /auth/me"
        assert refreshed.full_name == "Новое Имя"


# ---------------------------------------------------------------------------
# S-05: rate limiting login
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_login_rate_limit(client):
    email = f"{uuid.uuid4().hex}@example.com"
    statuses = []
    for _ in range(11):
        r = await client.post(
            "/api/auth/login",
            data={"username": email, "password": "wrong-password"},
        )
        statuses.append(r.status_code)
    assert statuses[:10] == [401] * 10
    assert statuses[10] == 429, "11-я попытка должна быть ограничена (429)"


# ---------------------------------------------------------------------------
# S-12: валидация URL источника
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_source_rejects_non_http_scheme(client, make_user):
    admin = await make_user("admin")
    headers = auth_headers(admin)

    r = await client.post(
        "/api/sources",
        json={
            "name": "Bad",
            "url": "https://example.com",
            "rss_url": "javascript:alert(1)",
            "language": "ru",
        },
        headers=headers,
    )
    assert r.status_code == 422

    r = await client.post(
        "/api/sources",
        json={"name": "Bad2", "url": "data:text/html,x", "language": "ru"},
        headers=headers,
    )
    assert r.status_code == 422

    r = await client.post(
        "/api/sources",
        json={
            "name": f"Good {uuid.uuid4().hex}",
            "url": f"https://example.com/{uuid.uuid4().hex}",
            "rss_url": "https://example.com/rss",
            "language": "ru",
        },
        headers=headers,
    )
    assert r.status_code == 201


# ---------------------------------------------------------------------------
# S-07: валидация аватара
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_avatar_rejects_fake_extension(client, make_user):
    user = await make_user("authorized")
    r = await client.post(
        "/api/profile/avatar",
        files={"file": ("avatar.png", b"this is not an image", "image/png")},
        headers=auth_headers(user),
    )
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_avatar_rejects_oversized(client, make_user):
    user = await make_user("authorized")
    big = b"\x89PNG\r\n\x1a\n" + b"0" * (5 * 1024 * 1024 + 10)
    r = await client.post(
        "/api/profile/avatar",
        files={"file": ("big.png", big, "image/png")},
        headers=auth_headers(user),
    )
    assert r.status_code == 400


@pytest.mark.asyncio
async def test_avatar_accepts_valid_png(client, make_user):
    user = await make_user("authorized")
    r = await client.post(
        "/api/profile/avatar",
        files={"file": ("ok.png", _PNG_1X1, "image/png")},
        headers=auth_headers(user),
    )
    assert r.status_code == 200