from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.products.repo.models import FactFieldDefinition


async def list_all(session: AsyncSession) -> list[FactFieldDefinition]:
    result = await session.execute(
        select(FactFieldDefinition).order_by(FactFieldDefinition.sort_order)
    )
    return list(result.scalars().all())
