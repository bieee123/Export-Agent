from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.demo.repo import demo_repo
from app.modules.identity.service.get_current_user import CurrentUser


async def list_claimed(
    session: AsyncSession, *, actor: CurrentUser, limit: int = 5
):
    return await demo_repo.list_claimed(
        session, actor.organization_id, now=datetime.now(UTC), limit=limit
    )
