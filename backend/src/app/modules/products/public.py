from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.products.repo import product_repo
from app.modules.products.repo.models import Product


async def get_product(session: AsyncSession, product_id: UUID) -> Product | None:
    return await product_repo.get(session, product_id)
