from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.messaging.repo.eval_models import EvalResult, EvalRun, EvalTestCase


async def list_cases(session: AsyncSession, purpose: str) -> list[EvalTestCase]:
    result = await session.execute(
        select(EvalTestCase)
        .where(EvalTestCase.purpose == purpose)
        .order_by(EvalTestCase.created_at)
    )
    return list(result.scalars().all())


async def create_run(
    session: AsyncSession,
    *,
    validator_version: str,
    model: str,
    created_by: UUID,
    total_cases: int,
) -> EvalRun:
    run = EvalRun(
        validator_version=validator_version,
        model=model,
        created_by=created_by,
        total_cases=total_cases,
        status="running",
    )
    session.add(run)
    await session.flush()
    return run


async def add_result(
    session: AsyncSession,
    *,
    eval_run_id: UUID,
    test_case_id: UUID,
    output_text: str,
    verdict: str,
    failure_type: str | None,
) -> EvalResult:
    result = EvalResult(
        eval_run_id=eval_run_id,
        test_case_id=test_case_id,
        output_text=output_text,
        verdict=verdict,
        failure_type=failure_type,
    )
    session.add(result)
    await session.flush()
    return result


async def get_run(session: AsyncSession, run_id: UUID) -> EvalRun | None:
    result = await session.execute(select(EvalRun).where(EvalRun.id == run_id))
    return result.scalar_one_or_none()


async def list_runs(session: AsyncSession, limit: int = 20) -> list[EvalRun]:
    result = await session.execute(
        select(EvalRun).order_by(EvalRun.created_at.desc()).limit(min(limit, 100))
    )
    return list(result.scalars().all())


async def list_results(session: AsyncSession, run_id: UUID) -> list[EvalResult]:
    result = await session.execute(
        select(EvalResult)
        .where(EvalResult.eval_run_id == run_id)
        .order_by(EvalResult.created_at)
    )
    return list(result.scalars().all())
