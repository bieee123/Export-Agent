from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.session import get_session
from app.core.security.csrf import clear_auth_cookies, require_csrf, set_auth_cookies
from app.core.security.origin import require_trusted_origin
from app.modules.identity.api.deps import get_current_user
from app.modules.identity.api.schemas import (
    LoginRequest,
    LoginResponse,
    MeResponse,
    OrganizationResponse,
    UserResponse,
)
from app.modules.identity.service.get_current_user import CurrentUser
from app.modules.identity.service.login_user import login_user, logout_user

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    session: AsyncSession = Depends(get_session),
    _: None = Depends(require_trusted_origin),
) -> LoginResponse:
    result = await login_user(
        session,
        email=payload.email,
        password=payload.password,
        ip=request.client.host if request.client else None,
    )
    set_auth_cookies(
        response,
        session_token=result.session_token,
        csrf_token=result.csrf_token,
    )
    response.headers["Cache-Control"] = "no-store"
    return LoginResponse(
        user=UserResponse.model_validate(result.user),
        csrf_token=result.csrf_token,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    request: Request,
    response: Response,
    user: CurrentUser = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    _csrf: None = Depends(require_csrf),
    _origin: None = Depends(require_trusted_origin),
) -> Response:
    await logout_user(
        session,
        actor=user,
        ip=request.client.host if request.client else None,
    )
    clear_auth_cookies(response)
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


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
