"""Seed test users for each role."""
import asyncio
import os
from app.database import AsyncSessionLocal
from app.models import User, Role
from app.config import get_settings
from sqlalchemy import select

settings = get_settings()

from app.api.auth import get_password_hash


async def seed_test_users():
    # В production по умолчанию запрещаем создавать предсказуемых пользователей.
    if settings.ENVIRONMENT == "production" and os.getenv("ALLOW_TEST_SEED") != "true":
        raise SystemExit(
            "Отказ: seed_test_users запрещён в production. "
            "Установите ALLOW_TEST_SEED=true только для явной локальной отладки."
        )
    async with AsyncSessionLocal() as db:
        # Ensure roles exist
        result = await db.execute(select(Role))
        roles = {r.name: r for r in result.scalars().all()}
        
        test_users = [
            {"email": "user@example.com", "password": "user123", "full_name": "Test User", "role": "authorized"},
            {"email": "moder@example.com", "password": "moder123", "full_name": "Test Moderator", "role": "moderator"},
            {"email": "contributor@example.com", "password": "contributor123", "full_name": "Test Contributor", "role": "contributor"},
            {"email": "admin@example.com", "password": "admin123", "full_name": "Test Admin", "role": "admin"},
        ]

        for u in test_users:
            existing = await db.execute(select(User).where(User.email == u["email"]))
            if existing.scalar_one_or_none():
                print(f"User {u['email']} already exists, skipping")
                continue

            role = roles.get(u["role"])
            if not role:
                print(f"Role {u['role']} not found!")
                continue

            user = User(
                email=u["email"],
                hashed_password=get_password_hash(u["password"]),
                full_name=u["full_name"],
                role_id=role.id,
                is_active=True,
                privacy_policy_accepted=True,
                privacy_policy_version=settings.CONSENT_PRIVACY_POLICY_VERSION,
                terms_accepted=True,
                terms_version=settings.CONSENT_TERMS_VERSION,
            )
            db.add(user)
            print(f"Created user: {u['email']} ({u['role']})")

        await db.commit()
        print("Done!")


if __name__ == "__main__":
    asyncio.run(seed_test_users())