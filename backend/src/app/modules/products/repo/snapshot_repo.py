from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.products.repo.models import FactSheetSnapshot


async def next_version(session: AsyncSession, product_id: UUID) -> int:
    result = await session.execute(
        select(func.max(FactSheetSnapshot.version)).where(
            FactSheetSnapshot.product_id == product_id
        )
    )
    return int(result.scalar_one() or 0) + 1


async def create(
    session: AsyncSession,
    *,
    product_id: UUID,
    version: int,
    snapshot_json: dict[str, Any],
    snapshot_hash: str,
    created_by: UUID,
) -> FactSheetSnapshot:
    snapshot = FactSheetSnapshot(
        product_id=product_id,
        version=version,
        snapshot_json=snapshot_json,
        snapshot_hash=snapshot_hash,
        created_by=created_by,
    )
    session.add(snapshot)
    await session.flush()
    return snapshot
