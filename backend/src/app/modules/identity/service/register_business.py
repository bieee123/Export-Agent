from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit.audit_log import write_audit
from app.core.db.rls import set_tenant_context
from app.core.errors.base import AppError
from app.core.security.rate_limit import check_login_rate_limit
from app.modules.identity.repo import user_repo
from app.modules.identity.repo.models import Organization, SellerVerification, User

CHECK_TYPES = (
    "nib",
    "website_ownership",
    "business_address",
    "export_history",
    "owner_identity",
)


async def _create_org_user(
    session: AsyncSession,
    *,
    company_name: str,
    email: str,
    country_code: str,
    website_url: str | None,
) -> User:
    organization = Organization(
        name=company_name.strip(),
        country_code=country_code.upper(),
        website_url=website_url,
        status="pending",
        stage="pilot",
    )
    session.add(organization)
    await session.flush()
    user = User(
        organization_id=organization.id,
        email=email,
        password_hash=None,
        role="seller_owner",
        status="active",
    )
    session.add(user)
    await session.flush()
    for check_type in CHECK_TYPES:
        session.add(
            SellerVerification(organization_id=organization.id, check_type=check_type)
        )
    return user


async def register_business(
    session: AsyncSession,
    *,
    company_name: str,
    email: str,
    country_code: str,
    website_url: str | None,
    ip: str | None,
) -> User:
    normalized = email.strip().lower()
    check_login_rate_limit(f"register:{ip or 'unknown'}")
    if await user_repo.find_by_email(session, normalized) is not None:
        raise AppError("IDN-010", "Email sudah terdaftar.", status_code=409)
    await set_tenant_context(
        session, user_id=UUID(int=0), organization_id=None, role="platform_admin"
    )
    user = await _create_org_user(
        session,
        company_name=company_name,
        email=normalized,
        country_code=country_code,
        website_url=website_url,
    )
    await write_audit(
        session,
        actor_user_id=None,
        actor_type="system",
        organization_id=user.organization_id,
        action="auth.register",
        entity_type="user",
        entity_id=user.id,
        after={"role": "seller_owner"},
        ip=ip,
    )
    await session.flush()
    return user


async def rollback_registration(
    session: AsyncSession, *, user_id: UUID, ip: str | None
) -> None:
    await set_tenant_context(
        session, user_id=UUID(int=0), organization_id=None, role="platform_admin"
    )
    user = await user_repo.get_by_id(session, user_id)
    if user is None:
        return
    organization_id = user.organization_id
    checks = await session.scalars(
        select(SellerVerification).where(
            SellerVerification.organization_id == organization_id
        )
    )
    for row in checks:
        await session.delete(row)
    await session.delete(user)
    if organization_id is not None:
        organization = await session.get(Organization, organization_id)
        if organization is not None and organization.status == "pending":
            organization.status = "rejected"
    await session.flush()
