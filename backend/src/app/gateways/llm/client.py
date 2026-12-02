from __future__ import annotations

import hashlib
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import get_settings
from app.core.db.rls import set_tenant_context
from app.core.db.session import SessionLocal
from app.core.errors.base import AppError, BudgetExceededError
from app.gateways.llm.base import LlmProvider, ProviderResult
from app.gateways.llm.factory import build_provider
from app.modules.ai_ops.errors import BUDGET_NOT_FOUND, KILL_SWITCH
from app.modules.ai_ops.repo import budget_repo, llm_run_repo
from app.modules.ai_ops.repo.models import BudgetLimit


@dataclass(frozen=True)
class LlmResult:
    text: str
    run_id: UUID
    cost_usd: Decimal


def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def _cost_usd(tokens: int) -> Decimal:
    rate = Decimal(str(get_settings().llm_cost_per_1k_usd))
    return (Decimal(tokens) / Decimal(1000)) * rate


async def _record_blocked(
    *,
    organization_id: UUID | None,
    purpose: str,
    provider: str,
    model: str,
    input_tokens: int,
    reason: str,
    entity_type: str | None,
    entity_id: UUID | None,
    input_hash: str,
) -> None:
    async with SessionLocal() as session:
        async with session.begin():
            await set_tenant_context(
                session,
                user_id=UUID(int=0),
                organization_id=organization_id,
                role="platform_admin" if organization_id is None else "system",
            )
            await llm_run_repo.add(
                session,
                organization_id=organization_id,
                purpose=purpose,
                provider=provider,
                model=model,
                input_tokens=input_tokens,
                output_tokens=0,
                cost_usd=Decimal("0"),
                latency_ms=0,
                status="blocked_by_budget",
                error=reason,
                entity_type=entity_type,
                entity_id=entity_id,
                input_hash=input_hash,
            )


async def _blocked_error(
    *,
    organization_id: UUID | None,
    purpose: str,
    provider: LlmProvider,
    input_tokens: int,
    reason: str,
    entity_type: str | None,
    entity_id: UUID | None,
    input_hash: str,
    error: AppError,
) -> None:
    await _record_blocked(
        organization_id=organization_id,
        purpose=purpose,
        provider=provider.name,
        model=provider.model,
        input_tokens=input_tokens,
        reason=reason,
        entity_type=entity_type,
        entity_id=entity_id,
        input_hash=input_hash,
    )
    raise error


async def _validate_budget(
    budget: BudgetLimit | None,
    common: dict,
    estimated_cost: Decimal,
) -> None:
    if budget is None:
        await _blocked_error(
            **common,
            reason="budget_not_configured",
            error=AppError(
                BUDGET_NOT_FOUND, "Anggaran LLM belum dikonfigurasi.", status_code=429
            ),
        )
    if budget.is_killed:
        await _blocked_error(
            **common,
            reason="kill_switch",
            error=AppError(KILL_SWITCH, "Kill switch LLM aktif.", status_code=429),
        )
    if estimated_cost > Decimal(budget.limit_usd) - Decimal(budget.spent_usd):
        await _blocked_error(
            **common, reason="budget_exceeded", error=BudgetExceededError()
        )


async def _load_budget(
    session: AsyncSession,
    *,
    organization_id: UUID | None,
    purpose: str,
    provider: LlmProvider,
    input_tokens: int,
    estimated_cost: Decimal,
    entity_type: str | None,
    entity_id: UUID | None,
    input_hash: str,
) -> BudgetLimit:
    budget = await budget_repo.get_active(
        session, organization_id=organization_id, today=datetime.now(UTC).date()
    )
    common = {
        "organization_id": organization_id,
        "purpose": purpose,
        "provider": provider,
        "input_tokens": input_tokens,
        "entity_type": entity_type,
        "entity_id": entity_id,
        "input_hash": input_hash,
    }
    await _validate_budget(budget, common, estimated_cost)
    return budget


async def _complete(
    provider: LlmProvider, prompt: str, purpose: str
) -> tuple[ProviderResult, int]:
    started = time.perf_counter()
    result = await provider.complete(prompt, purpose=purpose)
    return result, int((time.perf_counter() - started) * 1000)


async def _record_success(
    session: AsyncSession,
    *,
    organization_id: UUID | None,
    purpose: str,
    provider: LlmProvider,
    input_tokens: int,
    result: ProviderResult,
    cost: Decimal,
    latency_ms: int,
    entity_type: str | None,
    entity_id: UUID | None,
    prompt: str,
):
    return await llm_run_repo.add(
        session,
        organization_id=organization_id,
        purpose=purpose,
        provider=provider.name,
        model=provider.model,
        input_tokens=input_tokens,
        output_tokens=result.output_tokens,
        cost_usd=cost,
        latency_ms=latency_ms,
        status="success",
        entity_type=entity_type,
        entity_id=entity_id,
        input_hash=hashlib.sha256(prompt.encode()).hexdigest(),
    )


async def call_llm(
    session: AsyncSession,
    *,
    purpose: str,
    prompt: str,
    organization_id: UUID | None = None,
    entity_type: str | None = None,
    entity_id: UUID | None = None,
) -> LlmResult:
    provider = build_provider()
    input_tokens = _estimate_tokens(prompt)
    budget = await _load_budget(
        session,
        organization_id=organization_id,
        purpose=purpose,
        provider=provider,
        input_tokens=input_tokens,
        estimated_cost=_cost_usd(input_tokens * 2),
        entity_type=entity_type,
        entity_id=entity_id,
        input_hash=hashlib.sha256(prompt.encode()).hexdigest(),
    )
    result, latency_ms = await _complete(provider, prompt, purpose)
    input_tokens = result.input_tokens or input_tokens
    cost = _cost_usd(input_tokens + result.output_tokens)
    budget.spent_usd = Decimal(budget.spent_usd) + cost
    run = await _record_success(
        session,
        organization_id=organization_id,
        purpose=purpose,
        provider=provider,
        input_tokens=input_tokens,
        result=result,
        cost=cost,
        latency_ms=latency_ms,
        entity_type=entity_type,
        entity_id=entity_id,
        prompt=prompt,
    )
    return LlmResult(text=result.text, run_id=run.id, cost_usd=cost)
