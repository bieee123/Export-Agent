from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.identity.repo.models import SellerVerification


async def list_for_org(
    session: AsyncSession, organization_id: UUID
) -> list[SellerVerification]:
    result = await session.execute(
        select(SellerVerification)
        .where(SellerVerification.organization_id == organization_id)
        .order_by(SellerVerification.check_type)
    )
    return list(result.scalars().all())


async def get_by_id(
    session: AsyncSession, verification_id: UUID
) -> SellerVerification | None:
    result = await session.execute(
        select(SellerVerification).where(SellerVerification.id == verification_id)
    )
    return result.scalar_one_or_none()


async def update_status(
    session: AsyncSession,
    verification: SellerVerification,
    *,
    status: str,
    notes: str | None,
    checked_by: UUID,
) -> SellerVerification:
    verification.status = status
    verification.notes = notes
    verification.checked_by = checked_by
    verification.checked_at = datetime.now(UTC)
    await session.flush()
    return verification
