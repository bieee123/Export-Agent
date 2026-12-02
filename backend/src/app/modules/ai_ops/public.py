from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.ai_ops.repo import budget_repo, llm_run_repo


async def list_budgets(session: AsyncSession):
    return await budget_repo.list_all(session)


async def list_llm_runs(session: AsyncSession, limit: int = 50):
    return await llm_run_repo.list_recent(session, limit=limit)
