"""Тесты Stage 3: Access + Refresh (rotation, reuse, logout, CSRF, cookie)."""

import asyncio
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt
from sqlalchemy import select, update

from app.config import get_settings
from app.database import AsyncSessionLocal
from app.models import RefreshToken, User
from app.api.auth import create_access_token, hash_refresh_token

settings = get_settings()
PW = "Password123"


@pytest.fixture(autouse=True)
def _reset_rate_limit():
    # Rate limiter in-memory — очищаем, чтобы тесты не мешали друг другу.
    from app import rate_limit as rl

    rl._buckets.clear()
    yield
    rl._buckets.clear()


async def _login(client, email, password=PW):
    r = await client.post(
        "/api/auth/login", data={"username": email, "password": password}
    )
    assert r.status_code == 200, r.text
    return r


def _csrf(client):
    return client.cookies.get(settings.CSRF_COOKIE_NAME)


def _rt(client):
    return client.cookies.get(settings.REFRESH_COOKIE_NAME)


def _cookie_header(rt, csrf):
    return (
        f"{settings.REFRESH_COOKIE_NAME}={rt}; "
        f"{settings.CSRF_COOKIE_NAME}={csrf}"
    )


async def _refresh(client, rt, csrf):
    """Refresh с явным Cookie-заголовком (детерминированно, без опоры на jar)."""
    client.cookies.clear()
    return await client.post(
        "/api/auth/refresh",
        headers={"X-CSRF-Token": csrf, "Cookie": _cookie_header(rt, csrf)},
    )


# ---------------------------------------------------------------------------
# Вход/регистрация + выдача токенов + атрибуты cookie
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_login_issues_tokens_and_cookie(client, make_user):
    user = await make_user("authorized")
    r = await _login(client, user.email)
    body = r.json()
    assert body["access_token"] and body["token_type"] == "bearer"

    set_cookies = "; ".join(r.headers.get_list("set-cookie"))
    assert "HttpOnly" in set_cookies
    assert "SameSite=lax" in set_cookies
    assert f"Path={settings.REFRESH_COOKIE_PATH}" in set_cookies

    # В БД хранится только хеш, не открытый токен.
    rt = _rt(client)
    assert rt and rt != hash_refresh_token(rt)
    async with AsyncSessionLocal() as db:
        rows = (await db.execute(select(RefreshToken))).scalars().all()
        assert any(row.token_hash == hash_refresh_token(rt) for row in rows)


@pytest.mark.asyncio
async def test_register_then_login(client):
    email = f"{uuid.uuid4().hex}@example.com"
    r = await client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": PW,
            "full_name": "Stage3",
            "privacy_policy_accepted": True,
            "privacy_policy_version": "1.0",
            "terms_accepted": True,
            "terms_version": "1.0",
        },
    )
    assert r.status_code == 201
    assert (await _login(client, email)).status_code == 200


# ---------------------------------------------------------------------------
# Access token
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_expired_access_token_rejected(client, make_user):
    user = await make_user("authorized")
    token = create_access_token({"sub": user.email}, expires_delta=timedelta(minutes=-1))
    r = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_old_jwt_without_typ_rejected(client, make_user):
    user = await make_user("authorized")
    old = jwt.encode(
        {"sub": user.email, "exp": datetime.now(timezone.utc) + timedelta(days=30)},
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )
    r = await client.get("/api/auth/me", headers={"Authorization": f"Bearer {old}"})
    assert r.status_code == 401


# ---------------------------------------------------------------------------
# Refresh + rotation + reuse
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_refresh_rotates_and_old_token_reuse_revokes_family(client, make_user):
    user = await make_user("authorized")
    await _login(client, user.email)
    csrf = _csrf(client)
    old_rt = _rt(client)

    r = await _refresh(client, old_rt, csrf)
    assert r.status_code == 200 and r.json()["access_token"]
    new_rt = _rt(client)
    assert new_rt and new_rt != old_rt
    new_csrf = _csrf(client)  # cookie обновлена при ротации

    # Повторное использование старого токена → 401 и отзыв всей цепочки.
    r2 = await _refresh(client, old_rt, new_csrf)
    assert r2.status_code == 401

    # Новый токен тоже отозван (семья).
    r3 = await _refresh(client, new_rt, new_csrf)
    assert r3.status_code == 401


@pytest.mark.asyncio
async def test_refresh_expired_rejected(client, make_user):
    user = await make_user("authorized")
    await _login(client, user.email)
    csrf = _csrf(client)
    rt = _rt(client)
    async with AsyncSessionLocal() as db:
        await db.execute(
            update(RefreshToken)
            .where(RefreshToken.token_hash == hash_refresh_token(rt))
            .values(expires_at=datetime.now(timezone.utc) - timedelta(days=1))
        )
        await db.commit()
    r = await _refresh(client, rt, csrf)
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_refresh_inactive_user_rejected(client, make_user):
    user = await make_user("authorized")
    await _login(client, user.email)
    csrf = _csrf(client)
    rt = _rt(client)
    async with AsyncSessionLocal() as db:
        await db.execute(update(User).where(User.id == user.id).values(is_active=False))
        await db.commit()
    r = await _refresh(client, rt, csrf)
    assert r.status_code == 401


@pytest.mark.asyncio
async def test_concurrent_refresh_single_winner(client, make_user):
    user = await make_user("authorized")
    await _login(client, user.email)
    csrf = _csrf(client)
    rt = _rt(client)
    client.cookies.clear()
    cookie = _cookie_header(rt, csrf)

    async def do():
        return await client.post(
            "/api/auth/refresh",
            headers={"X-CSRF-Token": csrf, "Cookie": cookie},
        )

    r1, r2 = await asyncio.gather(do(), do())
    assert sorted([r1.status_code, r2.status_code]) == [200, 401]


# ---------------------------------------------------------------------------
# Logout / logout-all
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_logout_revokes_session(client, make_user):
    user = await make_user("authorized")
    await _login(client, user.email)
    csrf = _csrf(client)
    rt = _rt(client)
    r = await client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf})
    assert r.status_code == 200
    # Серверная сессия отозвана.
    r2 = await _refresh(client, rt, csrf)
    assert r2.status_code == 401


@pytest.mark.asyncio
async def test_logout_all_revokes_every_session(client, make_user):
    user = await make_user("authorized")
    await _login(client, user.email)
    rt1 = _rt(client)
    login2 = await _login(client, user.email)
    rt2 = _rt(client)
    access = login2.json()["access_token"]
    csrf = _csrf(client)  # актуальный CSRF после второго входа

    r = await client.post(
        "/api/auth/logout-all",
        headers={"Authorization": f"Bearer {access}", "X-CSRF-Token": csrf},
    )
    assert r.status_code == 200

    for rt in (rt1, rt2):
        rr = await _refresh(client, rt, csrf)
        assert rr.status_code == 401


# ---------------------------------------------------------------------------
# CSRF / Origin
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_refresh_requires_csrf(client, make_user):
    user = await make_user("authorized")
    await _login(client, user.email)
    rt = _rt(client)
    csrf = _csrf(client)
    client.cookies.clear()
    # Без CSRF-заголовка.
    r = await client.post(
        "/api/auth/refresh",
        headers={"Cookie": f"{settings.REFRESH_COOKIE_NAME}={rt}"},
    )
    assert r.status_code == 403
    # Неверный CSRF-заголовок при корректной cookie.
    bad = await client.post(
        "/api/auth/refresh",
        headers={
            "X-CSRF-Token": "wrong",
            "Cookie": _cookie_header(rt, csrf),
        },
    )
    assert bad.status_code == 403


@pytest.mark.asyncio
async def test_refresh_rejects_bad_origin(client, make_user):
    user = await make_user("authorized")
    await _login(client, user.email)
    csrf = _csrf(client)
    rt = _rt(client)
    client.cookies.clear()
    r = await client.post(
        "/api/auth/refresh",
        headers={
            "X-CSRF-Token": csrf,
            "Origin": "http://evil.example",
            "Cookie": _cookie_header(rt, csrf),
        },
    )
    assert r.status_code == 403