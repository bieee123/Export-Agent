from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.identity.repo import org_repo, user_repo, verification_repo
from app.modules.identity.repo.models import Organization, SellerVerification, User


async def get_org(session: AsyncSession, organization_id: UUID) -> Organization | None:
    return await org_repo.get_by_id(session, organization_id)


async def list_orgs(session: AsyncSession) -> list[Organization]:
    return await org_repo.list_all(session)


async def get_user(session: AsyncSession, user_id: UUID) -> User | None:
    return await user_repo.get_by_id(session, user_id)


async def count_users(session: AsyncSession, organization_id: UUID) -> int:
    return await user_repo.count_for_org(session, organization_id)


async def list_verifications(
    session: AsyncSession, organization_id: UUID
) -> list[SellerVerification]:
    return await verification_repo.list_for_org(session, organization_id)


async def get_verification(
    session: AsyncSession, verification_id: UUID
) -> SellerVerification | None:
    return await verification_repo.get_by_id(session, verification_id)


async def update_verification(
    session: AsyncSession,
    verification: SellerVerification,
    *,
    status: str,
    notes: str | None,
    checked_by: UUID,
) -> SellerVerification:
    return await verification_repo.update_status(
        session,
        verification,
        status=status,
        notes=notes,
        checked_by=checked_by,
    )
