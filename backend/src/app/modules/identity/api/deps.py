from __future__ import annotations

from uuid import UUID

import jwt
from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.session import get_session
from app.core.errors.base import AuthError, PermissionDeniedError
from app.core.security.tokens import decode_bridge_token
from app.modules.identity.errors import AUTH_REQUIRED, FORBIDDEN
from app.modules.identity.service.get_current_user import CurrentUser, load_current_user


async def get_current_user(
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> CurrentUser:
    authorization = request.headers.get("authorization", "")
    if not authorization.startswith("Bearer "):
        raise AuthError(AUTH_REQUIRED, "Autentikasi diperlukan.")
    token = authorization.removeprefix("Bearer ").strip()
    try:
        claims = decode_bridge_token(token)
        user_id = UUID(str(claims["sub"]))
        org_claim = claims.get("org")
        role_claim = str(claims["role"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise AuthError(AUTH_REQUIRED, "Sesi tidak valid atau kedaluwarsa.") from exc

    organization_id = UUID(org_claim) if org_claim else None
    return await load_current_user(
        session,
        user_id=user_id,
        organization_id=organization_id,
        role=role_claim,
    )


async def require_platform_admin(
    user: CurrentUser = Depends(get_current_user),
) -> CurrentUser:
    if user.role != "platform_admin":
        raise PermissionDeniedError(FORBIDDEN, "Hanya operator platform.")
    return user


async def require_seller(
    user: CurrentUser = Depends(get_current_user),
) -> CurrentUser:
    if user.role not in {"seller_owner", "seller_member"}:
        raise PermissionDeniedError(FORBIDDEN, "Hanya pengguna seller.")
    return user
