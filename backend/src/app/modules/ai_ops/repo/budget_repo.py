from __future__ import annotations

from datetime import date
from uuid import UUID

from sqlalchemy import case, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai_ops.repo.models import BudgetLimit


async def get_active(
    session: AsyncSession,
    *,
    organization_id: UUID | None,
    today: date,
) -> BudgetLimit | None:
    statement = (
        select(BudgetLimit)
        .where(
            BudgetLimit.period == "daily",
            BudgetLimit.period_start == today,
            or_(
                BudgetLimit.organization_id == organization_id,
                BudgetLimit.organization_id.is_(None),
            ),
        )
        .order_by(case((BudgetLimit.organization_id.is_(None), 1), else_=0))
        .limit(1)
        .with_for_update()
    )
    result = await session.execute(statement)
    return result.scalar_one_or_none()


async def get_by_id(session: AsyncSession, budget_id: UUID) -> BudgetLimit | None:
    result = await session.execute(select(BudgetLimit).where(BudgetLimit.id == budget_id))
    return result.scalar_one_or_none()


async def list_all(session: AsyncSession) -> list[BudgetLimit]:
    result = await session.execute(
        select(BudgetLimit).order_by(BudgetLimit.period_start.desc(), BudgetLimit.scope)
    )
    return list(result.scalars().all())
