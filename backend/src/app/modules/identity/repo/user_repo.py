from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.identity.repo.models import User


async def get_by_id(session: AsyncSession, user_id: UUID) -> User | None:
    result = await session.execute(select(User).where(User.id == user_id))
    return result.scalar_one_or_none()


async def count_for_org(session: AsyncSession, organization_id: UUID) -> int:
    result = await session.execute(
        text("SELECT count(*) FROM users WHERE organization_id = :org_id"),
        {"org_id": str(organization_id)},
    )
    return int(result.scalar_one())


async def find_for_login(session: AsyncSession, email: str) -> dict[str, Any] | None:
    result = await session.execute(
        text(
            """
            SELECT id, organization_id, email::text AS email, password_hash, role, status
            FROM auth_find_user(:email)
            """
        ),
        {"email": email},
    )
    row = result.mappings().first()
    return dict(row) if row else None


async def touch_last_login(session: AsyncSession, user_id: UUID) -> None:
    user = await get_by_id(session, user_id)
    if user is not None:
        user.last_login_at = datetime.now(UTC)
        await session.flush()
