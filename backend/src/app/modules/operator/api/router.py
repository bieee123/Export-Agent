from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.session import get_session
from app.core.security.csrf import require_csrf
from app.core.security.origin import require_trusted_origin
from app.modules.identity.api.deps import require_platform_admin
from app.modules.identity.service.get_current_user import CurrentUser
from app.modules.operator.api.schemas import (
    AuditLogResponse,
    SellerResponse,
    VerificationResponse,
    VerificationUpdateRequest,
)
from app.modules.operator.service import list_audit_logs, list_sellers, update_verification

router = APIRouter(prefix="/operator", tags=["operator"])


@router.get("/sellers", response_model=list[SellerResponse])
async def sellers(
    session: AsyncSession = Depends(get_session),
    _: CurrentUser = Depends(require_platform_admin),
) -> list[SellerResponse]:
    rows = await list_sellers.list_sellers(session)
    return [SellerResponse(**row) for row in rows]


@router.patch(
    "/verification-checks/{verification_id}",
    response_model=VerificationResponse,
)
async def patch_verification(
    verification_id: UUID,
    payload: VerificationUpdateRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
    actor: CurrentUser = Depends(require_platform_admin),
    _csrf: None = Depends(require_csrf),
    _origin: None = Depends(require_trusted_origin),
) -> VerificationResponse:
    check = await update_verification.update_verification(
        session,
        actor=actor,
        verification_id=verification_id,
        status=payload.status,
        notes=payload.notes,
        ip=request.client.host if request.client else None,
    )
    return VerificationResponse.model_validate(check)


@router.get("/audit-logs", response_model=list[AuditLogResponse])
async def audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    session: AsyncSession = Depends(get_session),
    _: CurrentUser = Depends(require_platform_admin),
) -> list[AuditLogResponse]:
    rows = await list_audit_logs.list_audit_logs(session, limit=limit)
    return [AuditLogResponse.model_validate(row) for row in rows]
