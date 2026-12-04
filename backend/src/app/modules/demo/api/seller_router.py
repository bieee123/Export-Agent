from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.session import get_session
from app.modules.demo.api.schemas import DemoDetailResponse, DemoSummaryResponse
from app.modules.demo.service.claim_demo import claim_demo
from app.modules.demo.service.list_claimed import list_claimed
from app.modules.identity.api.deps import require_seller
from app.modules.identity.service.get_current_user import CurrentUser

router = APIRouter(prefix="/demo-requests", tags=["demo-seller"])


@router.get("", response_model=list[DemoSummaryResponse])
async def list_demo_requests(
    session: AsyncSession = Depends(get_session),
    actor: CurrentUser = Depends(require_seller),
) -> list[DemoSummaryResponse]:
    rows = await list_claimed(session, actor=actor)
    return [DemoSummaryResponse.model_validate(row) for row in rows]


@router.post("/{demo_id}/claim", response_model=DemoDetailResponse)
async def claim_demo_request(
    demo_id: UUID,
    request: Request,
    session: AsyncSession = Depends(get_session),
    actor: CurrentUser = Depends(require_seller),
) -> DemoDetailResponse:
    row = await claim_demo(
        session,
        actor=actor,
        demo_id=demo_id,
        ip=request.client.host if request.client else None,
    )
    return DemoDetailResponse.model_validate(row)
