from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.rls import set_tenant_context
from app.core.errors.base import AuthError
from app.modules.identity.errors import AUTH_REQUIRED
from app.modules.identity.repo import org_repo, user_repo


@dataclass(frozen=True)
class CurrentUser:
    id: UUID
    organization_id: UUID | None
    email: str
    role: str
    status: str
    organization_name: str | None
    organization_country_code: str | None
    organization_status: str | None
    organization_stage: str | None


def _invalid_session() -> None:
    raise AuthError(AUTH_REQUIRED, "Sesi tidak valid atau kedaluwarsa.")


async def _load_org(session: AsyncSession, user):
    if user.organization_id is None:
        return None
    organization = await org_repo.get_by_id(session, user.organization_id)
    if organization is None:
        raise AuthError(AUTH_REQUIRED, "Organisasi tidak ditemukan.")
    return organization


async def load_current_user(
    session: AsyncSession,
    *,
    user_id: UUID,
    organization_id: UUID | None,
    role: str,
) -> CurrentUser:
    await set_tenant_context(
        session,
        user_id=user_id,
        organization_id=organization_id,
        role=role,
    )
    user = await user_repo.get_by_id(session, user_id)
    if user is None or user.status != "active":
        _invalid_session()
    if user.role != role or user.organization_id != organization_id:
        _invalid_session()
    organization = await _load_org(session, user)
    return CurrentUser(
        id=user.id,
        organization_id=user.organization_id,
        email=user.email,
        role=user.role,
        status=user.status,
        organization_name=organization.name if organization else None,
        organization_country_code=organization.country_code if organization else None,
        organization_status=organization.status if organization else None,
        organization_stage=organization.stage if organization else None,
    )
