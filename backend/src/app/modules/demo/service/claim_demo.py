from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit.audit_log import write_audit
from app.core.errors.base import AppError, NotFoundError
from app.modules.demo.repo import demo_repo
from app.modules.demo.repo.models import DemoRequest
from app.modules.identity.service.get_current_user import CurrentUser


async def claim_demo(
    session: AsyncSession,
    *,
    actor: CurrentUser,
    demo_id: UUID,
    ip: str | None,
) -> DemoRequest:
    row = await demo_repo.get(session, demo_id)
    if row is None:
        raise NotFoundError("DEM-008", "Demo tidak ditemukan.")
    if row.converted_organization_id not in (None, actor.organization_id):
        raise NotFoundError("DEM-008", "Demo tidak ditemukan.")
    if row.status != "completed":
        raise AppError("DEM-012", "Demo belum selesai.", status_code=400)
    if row.expires_at <= datetime.now(UTC):
        raise NotFoundError("DEM-008", "Demo tidak ditemukan.")
    if row.converted_organization_id is None:
        row.converted_organization_id = actor.organization_id
    await write_audit(
        session,
        actor_user_id=actor.id,
        actor_type="user",
        organization_id=actor.organization_id,
        action="demo.claimed",
        entity_type="demo_request",
        entity_id=row.id,
        ip=ip,
    )
    await session.flush()
    return row
