from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.demo.repo.models import DemoRequest


async def create(
    session: AsyncSession,
    *,
    website_url: str,
    domain: str,
    ip_hash: str,
    expires_at: datetime,
) -> DemoRequest:
    row = DemoRequest(
        website_url=website_url,
        domain=domain,
        ip_hash=ip_hash,
        status="queued",
        buyer_preview=[],
        expires_at=expires_at,
    )
    session.add(row)
    await session.flush()
    return row


async def get(session: AsyncSession, demo_id: UUID) -> DemoRequest | None:
    result = await session.execute(select(DemoRequest).where(DemoRequest.id == demo_id))
    return result.scalar_one_or_none()


async def find_cached(
    session: AsyncSession, *, domain: str, since: datetime
) -> DemoRequest | None:
    result = await session.execute(
        select(DemoRequest)
        .where(
            DemoRequest.domain == domain,
            DemoRequest.status == "completed",
            DemoRequest.created_at >= since,
            DemoRequest.top_countries.is_not(None),
        )
        .order_by(DemoRequest.created_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()


async def list_claimed(
    session: AsyncSession, organization_id: UUID, *, now: datetime, limit: int = 5
) -> list[DemoRequest]:
    result = await session.execute(
        select(DemoRequest)
        .where(
            DemoRequest.converted_organization_id == organization_id,
            DemoRequest.expires_at > now,
        )
        .order_by(DemoRequest.created_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def count_since(
    session: AsyncSession,
    *,
    since: datetime,
    ip_hash: str | None = None,
    domain: str | None = None,
) -> int:
    statement = (
        select(func.count())
        .select_from(DemoRequest)
        .where(
            DemoRequest.created_at >= since,
            DemoRequest.cached.is_(False),
        )
    )
    if ip_hash is not None:
        statement = statement.where(DemoRequest.ip_hash == ip_hash)
    if domain is not None:
        statement = statement.where(DemoRequest.domain == domain)
    return int(await session.scalar(statement) or 0)


async def delete_expired(session: AsyncSession, now: datetime) -> int:
    result = await session.execute(
        delete(DemoRequest).where(DemoRequest.expires_at < now)
    )
    return result.rowcount or 0
