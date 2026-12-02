from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.session import get_session
from app.core.errors.base import NotFoundError
from app.core.security.csrf import require_csrf
from app.core.security.origin import require_trusted_origin
from app.modules.identity.api.deps import require_platform_admin
from app.modules.identity.service.get_current_user import CurrentUser
from app.modules.messaging.service import run_eval as eval_service
from app.modules.operator.api.eval_schemas import EvalResultResponse, EvalRunResponse

eval_router = APIRouter(prefix="/operator/eval-runs", tags=["operator"])


@eval_router.post("", response_model=EvalRunResponse, status_code=201)
async def run_eval(
    request: Request,
    session: AsyncSession = Depends(get_session),
    actor: CurrentUser = Depends(require_platform_admin),
    _csrf: None = Depends(require_csrf),
    _origin: None = Depends(require_trusted_origin),
) -> EvalRunResponse:
    run = await eval_service.run_eval(
        session,
        actor=actor,
        ip=request.client.host if request.client else None,
    )
    return EvalRunResponse.model_validate(run)


@eval_router.get("", response_model=list[EvalRunResponse])
async def list_eval_runs(
    session: AsyncSession = Depends(get_session),
    _: CurrentUser = Depends(require_platform_admin),
) -> list[EvalRunResponse]:
    runs = await eval_service.list_runs(session)
    return [EvalRunResponse.model_validate(run) for run in runs]


@eval_router.get("/{run_id}/results", response_model=list[EvalResultResponse])
async def list_eval_results(
    run_id: UUID,
    session: AsyncSession = Depends(get_session),
    _: CurrentUser = Depends(require_platform_admin),
) -> list[EvalResultResponse]:
    rows = await eval_service.list_results(session, run_id)
    return [EvalResultResponse.model_validate(row) for row in rows]


@eval_router.get("/{run_id}", response_model=EvalRunResponse)
async def get_eval_run(
    run_id: UUID,
    session: AsyncSession = Depends(get_session),
    _: CurrentUser = Depends(require_platform_admin),
) -> EvalRunResponse:
    run = await eval_service.get_run(session, run_id)
    if run is None:
        raise NotFoundError("AIO-004", "Eval run tidak ditemukan.")
    return EvalRunResponse.model_validate(run)
