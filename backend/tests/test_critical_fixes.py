"""Critical-fix regression tests for the MoodNews backend.

Covers:
- registration on a clean (roles-seeded) database;
- idempotent role seeding;
- complaints on both article types;
- profile update and avatar upload;
- RBAC for authorized/contributor/moderator/admin;
- contributor cannot self-approve / self-assign as moderator;
- regular users cannot list other users' unpublished articles.
"""

import base64
import os
import uuid
from datetime import datetime

import pytest
from sqlalchemy import func, select

from app.api.auth import create_access_token
from app.api.profile import UPLOAD_DIR
from app.database import AsyncSessionLocal, seed_initial_roles
from app.models import (
    Article,
    NewsSource,
    Role,
    User,
    UserArticle,
    UserArticleStatus,
    UserArticleType,
)

# A minimal valid 1x1 PNG.
_PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk"
    "+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


def auth(user: User) -> dict:
    return {"Authorization": f"Bearer {create_access_token({'sub': user.email})}"}


async def _create_source_and_article(suffix: str) -> tuple[NewsSource, Article]:
    async with AsyncSessionLocal() as db:
        source = NewsSource(
            name=f"Source {suffix}",
            url=f"https://example.test/{suffix}",
            rss_url=f"https://example.test/{suffix}.rss",
            language="ru",
            is_active=True,
        )
        db.add(source)
        await db.flush()
        article = Article(
            title=f"Article {suffix}",
            url=f"https://example.test/article/{suffix}",
            published_at=datetime.utcnow(),
            source_id=source.id,
        )
        db.add(article)
        await db.commit()
        await db.refresh(source)
        await db.refresh(article)
        return source, article


async def _create_user_article(
    author_id: int, status: UserArticleStatus, suffix: str
) -> UserArticle:
    async with AsyncSessionLocal() as db:
        ua = UserArticle(
            title=f"UA {suffix}",
            content=f"Content {suffix}",
            type=UserArticleType.ARTICLE,
            status=status,
            author_id=author_id,
            published_at=datetime.utcnow() if status == UserArticleStatus.APPROVED else None,
        )
        db.add(ua)
        await db.commit()
        await db.refresh(ua)
        return ua


# ---------------------------------------------------------------------------
# Roles / registration
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_system_roles_seeded_and_idempotent():
    async with AsyncSessionLocal() as db:
        before = (await db.execute(select(func.count(Role.id)))).scalar_one()
        added = await seed_initial_roles(db)
        after = (await db.execute(select(func.count(Role.id)))).scalar_one()
        names = set((await db.execute(select(Role.name))).scalars().all())

    assert added == 0, "second seeding must not add duplicates"
    assert before == after
    assert {"unauthorized", "authorized", "contributor", "moderator", "admin"} <= names


@pytest.mark.asyncio
async def test_register_on_clean_database(client):
    email = f"{uuid.uuid4().hex}@example.com"
    resp = await client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "Password123",
            "full_name": "Clean User",
            "privacy_policy_accepted": True,
            "privacy_policy_version": "1.0",
            "terms_accepted": True,
            "terms_version": "1.0",
        },
    )
    assert resp.status_code == 201, resp.text
    body = resp.json()
    assert body["email"] == email
    assert body["role"] == "authorized"

    # Duplicate registration is rejected.
    dup = await client.post(
        "/api/auth/register",
        json={
            "email": email,
            "password": "Password123",
            "full_name": "Clean User",
            "privacy_policy_accepted": True,
            "privacy_policy_version": "1.0",
            "terms_accepted": True,
            "terms_version": "1.0",
        },
    )
    assert dup.status_code == 400


# ---------------------------------------------------------------------------
# Complaints
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_complaint_on_article_and_user_article(client, make_user):
    _, article = await _create_source_and_article(uuid.uuid4().hex)
    author = await make_user("contributor")
    ua = await _create_user_article(author.id, UserArticleStatus.APPROVED, uuid.uuid4().hex)
    reporter = await make_user("authorized")

    r_article = await client.post(
        "/api/complaints",
        json={"article_id": article.id, "reason": "spam"},
        headers=auth(reporter),
    )
    assert r_article.status_code == 201, r_article.text
    assert r_article.json()["article_id"] == article.id

    r_ua = await client.post(
        "/api/complaints",
        json={"user_article_id": ua.id, "reason": "spam"},
        headers=auth(reporter),
    )
    assert r_ua.status_code == 201, r_ua.text
    assert r_ua.json()["user_article_id"] == ua.id


# ---------------------------------------------------------------------------
# Profile
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_profile_update_and_avatar_upload(client, make_user):
    user = await make_user("authorized")
    headers = auth(user)

    upd = await client.put("/api/profile", json={"name": "New Name"}, headers=headers)
    assert upd.status_code == 200, upd.text
    assert upd.json()["name"] == "New Name"

    up = await client.post(
        "/api/profile/avatar",
        files={"file": ("avatar.png", _PNG_1X1, "image/png")},
        headers=headers,
    )
    assert up.status_code == 200, up.text
    avatar_url = up.json()["avatarUrl"]
    assert avatar_url and avatar_url.startswith("/uploads/avatars/")

    # Cleanup the file created by this test only.
    filename = avatar_url.split("/")[-1]
    path = os.path.join(UPLOAD_DIR, filename)
    try:
        if os.path.exists(path):
            os.remove(path)
    except OSError:
        pass


# ---------------------------------------------------------------------------
# Moderation / self-approval
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_contributor_cannot_self_approve(client, make_user):
    contributor = await make_user("contributor")
    moderator = await make_user("moderator")
    headers = auth(contributor)

    created = await client.post(
        "/api/user-articles",
        json={
            "title": "Self approve",
            "content": "body",
            "status": "approved",
        },
        headers=headers,
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["status"] == "pending", "contributor must not publish directly"
    assert body["published_at"] is None
    assert body["moderator_id"] is None
    article_id = body["id"]

    # Author must not be able to self-approve via update.
    upd = await client.put(
        f"/api/user-articles/{article_id}",
        json={"status": "approved"},
        headers=headers,
    )
    assert upd.status_code == 200, upd.text
    assert upd.json()["status"] == "pending"
    assert upd.json()["moderator_id"] is None

    # Community create endpoint must behave the same.
    post = await client.post(
        "/api/community/posts",
        json={"title": "Community self approve", "content": "body", "status": "approved"},
        headers=headers,
    )
    assert post.status_code == 201, post.text
    assert post.json()["status"] == "pending"
    post_id = post.json()["id"]

    # A moderator can approve the pending community post.
    mod = await client.post(
        f"/api/community/posts/{post_id}/moderate",
        json={"action": "approve"},
        headers=auth(moderator),
    )
    assert mod.status_code == 200, mod.text
    assert mod.json()["status"] == "approved"
    # CommunityPostResponse does not expose moderator_id; verify it in the DB.
    async with AsyncSessionLocal() as db:
        stored = (
            await db.execute(select(UserArticle).where(UserArticle.id == post_id))
        ).scalar_one()
    assert stored.moderator_id == moderator.id
    assert stored.published_at is not None


@pytest.mark.asyncio
async def test_moderator_can_approve_user_article(client, make_user):
    contributor = await make_user("contributor")
    moderator = await make_user("moderator")
    ua = await _create_user_article(contributor.id, UserArticleStatus.PENDING, uuid.uuid4().hex)

    resp = await client.put(
        f"/api/user-articles/{ua.id}",
        json={"status": "approved"},
        headers=auth(moderator),
    )
    assert resp.status_code == 200, resp.text
    assert resp.json()["status"] == "approved"
    assert resp.json()["moderator_id"] == moderator.id
    assert resp.json()["published_at"] is not None


# ---------------------------------------------------------------------------
# Visibility of unpublished articles
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_regular_user_cannot_list_others_unpublished(client, make_user):
    author = await make_user("contributor")
    other = await make_user("contributor")
    moderator = await make_user("moderator")
    plain = await make_user("authorized")

    ua = await _create_user_article(author.id, UserArticleStatus.PENDING, uuid.uuid4().hex)

    # Other regular user: must not see author's pending article.
    r_other = await client.get(
        "/api/user-articles?status=pending", headers=auth(other)
    )
    assert r_other.status_code == 200, r_other.text
    ids = [item["id"] for item in r_other.json()["items"]]
    assert ua.id not in ids

    # Owner can see own pending article.
    r_owner = await client.get(
        "/api/user-articles?status=pending", headers=auth(author)
    )
    assert r_owner.status_code == 200, r_owner.text
    assert ua.id in [item["id"] for item in r_owner.json()["items"]]

    # Moderator can see any pending article.
    r_mod = await client.get(
        "/api/user-articles?status=pending", headers=auth(moderator)
    )
    assert r_mod.status_code == 200, r_mod.text
    assert ua.id in [item["id"] for item in r_mod.json()["items"]]

    # Default public feed excludes pending.
    r_public = await client.get("/api/user-articles", headers=auth(plain))
    assert r_public.status_code == 200, r_public.text
    assert ua.id not in [item["id"] for item in r_public.json()["items"]]


# ---------------------------------------------------------------------------
# RBAC matrix
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_rbac_matrix(client, make_user):
    authorized = await make_user("authorized")
    contributor = await make_user("contributor")
    moderator = await make_user("moderator")
    admin = await make_user("admin")

    # Only contributor+ can create user articles.
    r_forbidden = await client.post(
        "/api/user-articles",
        json={"title": "nope", "content": "body"},
        headers=auth(authorized),
    )
    assert r_forbidden.status_code == 403

    r_ok = await client.post(
        "/api/user-articles",
        json={"title": "ok", "content": "body"},
        headers=auth(contributor),
    )
    assert r_ok.status_code == 201, r_ok.text

    # Only admin can create news sources.
    for user, expected in ((contributor, 403), (moderator, 403), (admin, 201)):
        resp = await client.post(
            "/api/sources",
            json={
                "name": f"Src {uuid.uuid4().hex}",
                "url": f"https://example.test/{uuid.uuid4().hex}",
                "language": "ru",
                "is_active": True,
            },
            headers=auth(user),
        )
        assert resp.status_code == expected, (user.role, resp.text)

    # Only admin can create roles.
    role_name = f"custom_{uuid.uuid4().hex[:8]}"
    r_role = await client.post(
        "/api/roles", params={"name": role_name}, headers=auth(admin)
    )
    assert r_role.status_code == 201, r_role.text

    r_role_forbidden = await client.post(
        "/api/roles", params={"name": role_name + "_x"}, headers=auth(moderator)
    )
    assert r_role_forbidden.status_code == 403