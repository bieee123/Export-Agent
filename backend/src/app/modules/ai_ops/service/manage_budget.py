from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit.audit_log import write_audit
from app.core.errors.base import NotFoundError
from app.modules.ai_ops.errors import BUDGET_NOT_FOUND
from app.modules.ai_ops.repo import budget_repo, llm_run_repo
from app.modules.identity.service.get_current_user import CurrentUser


async def list_budgets(session: AsyncSession):
    return await budget_repo.list_all(session)


async def list_llm_runs(session: AsyncSession, limit: int = 50):
    return await llm_run_repo.list_recent(session, limit=limit)


async def set_kill_switch(
    session: AsyncSession,
    *,
    actor: CurrentUser,
    budget_id: UUID,
    is_killed: bool,
    ip: str | None,
):
    budget = await budget_repo.get_by_id(session, budget_id)
    if budget is None:
        raise NotFoundError(BUDGET_NOT_FOUND, "Budget tidak ditemukan.")
    before = {"is_killed": budget.is_killed}
    budget.is_killed = is_killed
    await session.flush()
    await write_audit(
        session,
        actor_user_id=actor.id,
        actor_type="user",
        organization_id=actor.organization_id,
        action="budget.kill" if is_killed else "budget.unkill",
        entity_type="budget_limit",
        entity_id=budget.id,
        before=before,
        after={"is_killed": is_killed},
        ip=ip,
    )
    return budget
