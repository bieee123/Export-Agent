from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit.audit_log import write_audit
from app.core.db.rls import set_tenant_context
from app.core.errors.base import AppError, NotFoundError
from app.modules.demo.repo import demo_repo


async def request_pilot(
    session: AsyncSession,
    *,
    demo_id: UUID,
    email: str,
    consent: bool,
    ip: str | None,
) -> None:
    if not consent:
        raise AppError(
            "DEM-009",
            "Persetujuan dihubungi wajib dicentang.",
            status_code=400,
        )
    row = await demo_repo.get(session, demo_id)
    if row is None:
        raise NotFoundError("DEM-008", "Demo tidak ditemukan.")
    if row.status != "completed":
        raise AppError("DEM-010", "Demo belum selesai.", status_code=400)
    row.contact_email = email.strip().lower()
    row.marketing_consent = True
    await set_tenant_context(
        session, user_id=UUID(int=0), organization_id=None, role="platform_admin"
    )
    await write_audit(
        session,
        actor_user_id=None,
        actor_type="system",
        organization_id=None,
        action="pilot_requested",
        entity_type="demo_request",
        entity_id=row.id,
        after={"marketing_consent": True},
        ip=ip,
    )
    await session.flush()
