from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import Role
from app.schemas import RoleResponse
from app.api.deps import require_authorized, require_admin

router = APIRouter(prefix="/roles", tags=["Roles"])


@router.get("", response_model=list[RoleResponse])
async def list_roles(
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated = Depends(require_authorized),
):
    result = await db.execute(select(Role).order_by(Role.id))
    return result.scalars().all()


@router.get("/{role_id}", response_model=RoleResponse)
async def get_role(
    role_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated = Depends(require_authorized),
):
    result = await db.execute(select(Role).where(Role.id == role_id))
    role = result.scalar_one_or_none()
    if not role:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Role not found")
    return role


@router.post("", response_model=RoleResponse, status_code=status.HTTP_201_CREATED)
async def create_role(
    name: str,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated = Depends(require_admin),
):
    existing = (await db.execute(select(Role).where(Role.name == name))).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="Role already exists")
    role = Role(name=name)
    db.add(role)
    await db.commit()
    await db.refresh(role)
    return role


@router.delete("/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_role(
    role_id: int,
    db: Annotated[AsyncSession, Depends(get_db)],
    current_user: Annotated = Depends(require_admin),
):
    result = await db.execute(select(Role).where(Role.id == role_id))
    role = result.scalar_one_or_none()
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    if role.name in ("unauthorized", "authorized", "contributor", "moderator", "admin"):
        raise HTTPException(status_code=400, detail="Cannot delete system role")
    await db.delete(role)
    await db.commit()