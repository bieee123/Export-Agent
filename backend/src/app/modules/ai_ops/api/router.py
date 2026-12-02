from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.session import get_session
from app.core.security.csrf import require_csrf
from app.core.security.origin import require_trusted_origin
from app.modules.ai_ops.api.schemas import BudgetResponse, KillSwitchRequest, LlmRunResponse
from app.modules.ai_ops.service import manage_budget
from app.modules.identity.api.deps import require_platform_admin
from app.modules.identity.service.get_current_user import CurrentUser

router = APIRouter(prefix="/operator", tags=["operator"])


@router.get("/budgets", response_model=list[BudgetResponse])
async def list_budgets(
    session: AsyncSession = Depends(get_session),
    _: CurrentUser = Depends(require_platform_admin),
) -> list[BudgetResponse]:
    rows = await manage_budget.list_budgets(session)
    return [BudgetResponse.model_validate(row) for row in rows]


@router.get("/llm-runs", response_model=list[LlmRunResponse])
async def list_llm_runs(
    limit: int = Query(default=50, ge=1, le=200),
    session: AsyncSession = Depends(get_session),
    _: CurrentUser = Depends(require_platform_admin),
) -> list[LlmRunResponse]:
    rows = await manage_budget.list_llm_runs(session, limit=limit)
    return [LlmRunResponse.model_validate(row) for row in rows]


@router.post("/budgets/{budget_id}/kill", response_model=BudgetResponse)
async def set_kill_switch(
    budget_id: UUID,
    payload: KillSwitchRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
    actor: CurrentUser = Depends(require_platform_admin),
    _csrf: None = Depends(require_csrf),
    _origin: None = Depends(require_trusted_origin),
) -> BudgetResponse:
    row = await manage_budget.set_kill_switch(
        session,
        actor=actor,
        budget_id=budget_id,
        is_killed=payload.is_killed,
        ip=request.client.host if request.client else None,
    )
    return BudgetResponse.model_validate(row)
