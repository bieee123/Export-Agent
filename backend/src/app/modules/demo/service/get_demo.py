from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.demo.repo import demo_repo


async def get_demo(session: AsyncSession, demo_id: UUID):
    return await demo_repo.get(session, demo_id)
