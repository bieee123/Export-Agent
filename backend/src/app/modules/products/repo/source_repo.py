from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.products.repo.models import ProductSource


async def add(
    session: AsyncSession,
    *,
    product_id: UUID,
    source_type: str,
    url: str | None,
    content_text: str | None,
    content_hash: str | None,
    http_status: int | None,
    robots_allowed: bool | None,
    fetch_error: str | None = None,
) -> ProductSource:
    source = ProductSource(
        product_id=product_id,
        source_type=source_type,
        url=url,
        content_text=content_text,
        content_hash=content_hash,
        http_status=http_status,
        robots_allowed=robots_allowed,
        fetched_at=datetime.now(UTC),
        fetch_error=fetch_error,
    )
    session.add(source)
    await session.flush()
    return source
