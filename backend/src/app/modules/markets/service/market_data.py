from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.markets.repo import market_repo


async def list_hs_codes(session: AsyncSession):
    return await market_repo.list_hs_codes(session)


async def list_countries(session: AsyncSession):
    return await market_repo.list_countries(session)


async def get_run(session: AsyncSession, run_id: UUID):
    return await market_repo.get_run(session, run_id)


async def scores_for_run(session: AsyncSession, run_id: UUID):
    return await market_repo.scores_for_run(session, run_id)
