from __future__ import annotations

import secrets

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import get_settings
from app.core.db.session import get_session
from app.core.errors.base import AppError
from app.modules.identity.api.schemas import (
    InternalRegisterRequest,
    InternalRegisterResponse,
    InternalRollbackRequest,
)
from app.modules.identity.service.register_business import (
    register_business,
    rollback_registration,
)

router = APIRouter(prefix="/internal", tags=["internal"])


async def _require_internal_secret(request: Request) -> None:
    expected = get_settings().auth_bridge_secret
    provided = request.headers.get("x-internal-secret", "")
    if not secrets.compare_digest(provided, expected):
        raise AppError("IDN-011", "Internal request tidak valid.", status_code=403)


def _client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[-1].strip()[:64] or None
    return request.client.host if request.client else None


@router.post(
    "/register",
    response_model=InternalRegisterResponse,
    status_code=201,
    dependencies=[Depends(_require_internal_secret)],
)
async def internal_register(
    payload: InternalRegisterRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> InternalRegisterResponse:
    user = await register_business(
        session,
        company_name=payload.company_name,
        email=payload.email,
        country_code=payload.country_code,
        website_url=payload.website_url,
        ip=_client_ip(request),
    )
    return InternalRegisterResponse(
        user_id=user.id,
        organization_id=user.organization_id,
        email=user.email,
        role=user.role,
    )


@router.post(
    "/register/rollback",
    status_code=204,
    dependencies=[Depends(_require_internal_secret)],
)
async def internal_register_rollback(
    payload: InternalRollbackRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> None:
    await rollback_registration(
        session, user_id=payload.user_id, ip=_client_ip(request)
    )
