"""RBAC dependencies for role-based access control."""
from typing import Annotated, List
from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import User, Role
from app.api.auth import get_current_active_user


# Role hierarchy (higher number = more permissions)
ROLE_HIERARCHY = {
    "unauthorized": 0,
    "authorized": 1,
    "contributor": 2,
    "moderator": 3,
    "admin": 4,
}


async def get_user_with_role(
    current_user: Annotated[User, Depends(get_current_active_user)],
    db: Annotated[AsyncSession, Depends(get_db)],
) -> User:
    """Reload user with role relationship."""
    from sqlalchemy import select
    from sqlalchemy.orm import selectinload
    result = await db.execute(
        select(User)
        .options(selectinload(User.role_rel))
        .where(User.id == current_user.id)
    )
    return result.scalar_one()


def require_role(min_role: str):
    """Dependency that requires user to have at least min_role."""
    async def checker(
        user: Annotated[User, Depends(get_user_with_role)],
    ) -> User:
        user_role_level = ROLE_HIERARCHY.get(user.role_rel.name if user.role_rel else "authorized", 0)
        required_level = ROLE_HIERARCHY.get(min_role, 999)
        
        if user_role_level < required_level:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Required role: {min_role} or higher"
            )
        return user
    return checker


# Convenience dependencies for each role level
require_authorized = require_role("authorized")
require_contributor = require_role("contributor")
require_moderator = require_role("moderator")
require_admin = require_role("admin")


def require_roles(allowed_roles: List[str]):
    """Dependency that requires user to have one of the allowed roles."""
    async def checker(
        user: Annotated[User, Depends(get_user_with_role)],
    ) -> User:
        user_role = user.role_rel.name if user.role_rel else "authorized"
        if user_role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Allowed roles: {', '.join(allowed_roles)}"
            )
        return user
    return checker