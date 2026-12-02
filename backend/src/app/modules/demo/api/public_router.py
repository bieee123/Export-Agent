from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.session import get_session
from app.core.errors.base import NotFoundError
from app.core.security.origin import require_trusted_origin
from app.modules.demo.api.schemas import (
    DemoPilotRequest,
    DemoPilotResponse,
    DemoRequestCreate,
    DemoRequestResponse,
)
from app.modules.demo.service.get_demo import get_demo
from app.modules.demo.service.request_pilot import request_pilot
from app.modules.demo.service.start_demo import start_demo

router = APIRouter(prefix="/public/demo-requests", tags=["demo"])


def _client_ip(request: Request) -> str | None:
    # Behind the Next.js proxy every request appears local. The rightmost hop is
    # added by the trusted proxy; leftmost values may be client-supplied.
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[-1].strip()[:64] or None
    return request.client.host if request.client else None


@router.post("", response_model=DemoRequestResponse, status_code=201)
async def create_demo_request(
    payload: DemoRequestCreate,
    request: Request,
    session: AsyncSession = Depends(get_session),
    _origin: None = Depends(require_trusted_origin),
) -> DemoRequestResponse:
    row = await start_demo(
        session,
        website_url=payload.website_url.strip(),
        captcha_token=payload.captcha_token,
        consent=payload.consent,
        ip=_client_ip(request),
    )
    return DemoRequestResponse.model_validate(row)


@router.get("/{demo_id}", response_model=DemoRequestResponse)
async def get_demo_request(
    demo_id: UUID, session: AsyncSession = Depends(get_session)
) -> DemoRequestResponse:
    row = await get_demo(session, demo_id)
    if row is None:
        raise NotFoundError("DEM-008", "Demo tidak ditemukan.")
    return DemoRequestResponse.model_validate(row)


@router.post("/{demo_id}/pilot", response_model=DemoPilotResponse)
async def create_pilot_request(
    demo_id: UUID,
    payload: DemoPilotRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
    _origin: None = Depends(require_trusted_origin),
) -> DemoPilotResponse:
    await request_pilot(
        session,
        demo_id=demo_id,
        email=payload.email,
        consent=payload.marketing_consent,
        ip=_client_ip(request),
    )
    return DemoPilotResponse(status="recorded")
