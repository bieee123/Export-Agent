from __future__ import annotations

from fastapi import APIRouter, Depends

from app.modules.identity.api.deps import get_current_user
from app.modules.identity.api.schemas import (
    MeResponse,
    OrganizationResponse,
    UserResponse,
)
from app.modules.identity.service.get_current_user import CurrentUser

router = APIRouter(prefix="/auth", tags=["auth"])


@router.get("/me", response_model=MeResponse)
async def me(user: CurrentUser = Depends(get_current_user)) -> MeResponse:
    organization = None
    if user.organization_id is not None:
        organization = OrganizationResponse(
            id=user.organization_id,
            name=user.organization_name or "",
            country_code=user.organization_country_code or "",
            status=user.organization_status or "",
            stage=user.organization_stage or "",
        )
    return MeResponse(
        user=UserResponse(
            id=user.id,
            email=user.email,
            role=user.role,
            status=user.status,
            organization_id=user.organization_id,
        ),
        organization=organization,
    )
