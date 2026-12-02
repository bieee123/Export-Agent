from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai_ops.repo.models import LlmRun


async def add(
    session: AsyncSession,
    *,
    organization_id: UUID | None,
    purpose: str,
    provider: str,
    model: str,
    input_tokens: int,
    output_tokens: int,
    cost_usd: Decimal,
    latency_ms: int,
    status: str,
    error: str | None = None,
    entity_type: str | None = None,
    entity_id: UUID | None = None,
    input_hash: str | None = None,
) -> LlmRun:
    run = LlmRun(
        organization_id=organization_id,
        purpose=purpose,
        provider=provider,
        model=model,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        cost_usd=cost_usd,
        latency_ms=latency_ms,
        status=status,
        error=error,
        entity_type=entity_type,
        entity_id=entity_id,
        input_hash=input_hash,
    )
    session.add(run)
    await session.flush()
    return run


async def list_recent(session: AsyncSession, limit: int = 50) -> list[LlmRun]:
    result = await session.execute(
        select(LlmRun).order_by(LlmRun.created_at.desc()).limit(min(limit, 200))
    )
    return list(result.scalars().all())
