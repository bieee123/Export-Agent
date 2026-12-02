from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.products.repo.models import Product


async def create(
    session: AsyncSession,
    *,
    organization_id: UUID,
    name: str,
    website_url: str | None,
) -> Product:
    product = Product(
        organization_id=organization_id,
        name=name,
        primary_website_url=website_url,
        category="charcoal_briquette",
        status="draft",
    )
    session.add(product)
    await session.flush()
    return product


async def list_for_org(session: AsyncSession, organization_id: UUID) -> list[Product]:
    result = await session.execute(
        select(Product)
        .where(Product.organization_id == organization_id)
        .order_by(Product.created_at.desc())
    )
    return list(result.scalars().all())


async def get(session: AsyncSession, product_id: UUID) -> Product | None:
    result = await session.execute(select(Product).where(Product.id == product_id))
    return result.scalar_one_or_none()


async def set_status(session: AsyncSession, product: Product, status: str) -> Product:
    product.status = status
    await session.flush()
    return product


async def set_snapshot(session: AsyncSession, product: Product, snapshot_id: UUID) -> Product:
    product.current_snapshot_id = snapshot_id
    product.status = "confirmed"
    await session.flush()
    return product
