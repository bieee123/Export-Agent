from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit.audit_log import write_audit
from app.core.errors.base import NotFoundError
from app.modules.identity import public as identity
from app.modules.identity.errors import VERIFICATION_NOT_FOUND
from app.modules.identity.service.get_current_user import CurrentUser


async def update_verification(
    session: AsyncSession,
    *,
    actor: CurrentUser,
    verification_id: UUID,
    status: str,
    notes: str | None,
    ip: str | None,
):
    check = await identity.get_verification(session, verification_id)
    if check is None:
        raise NotFoundError(VERIFICATION_NOT_FOUND, "Verifikasi tidak ditemukan.")
    before = {"status": check.status, "notes": check.notes}
    await identity.update_verification(
        session,
        check,
        status=status,
        notes=notes,
        checked_by=actor.id,
    )
    await write_audit(
        session,
        actor_user_id=actor.id,
        actor_type="user",
        organization_id=check.organization_id,
        action="seller_verification.update",
        entity_type="seller_verification",
        entity_id=check.id,
        before=before,
        after={"status": status, "notes": notes},
        ip=ip,
    )
    return check
