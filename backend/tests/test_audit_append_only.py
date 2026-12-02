from __future__ import annotations

from uuid import UUID

import pytest
from sqlalchemy import update

from app.core.audit.models import AuditLog
from app.core.db.rls import set_tenant_context
from app.core.db.session import SessionLocal


@pytest.mark.asyncio
async def test_audit_log_is_append_only(admin_session):
    with admin_session.begin():
        row = AuditLog(
            actor_type="system",
            action="test.append_only",
            entity_type="test",
        )
        admin_session.add(row)
        admin_session.flush()
        audit_id = row.id

    async with SessionLocal() as session:
        async with session.begin():
            await set_tenant_context(
                session,
                user_id=UUID(int=0),
                organization_id=None,
                role="platform_admin",
            )
            with pytest.raises(Exception) as exc:
                await session.execute(
                    update(AuditLog)
                    .where(AuditLog.id == audit_id)
                    .values(action="tampered")
                )
            assert "append-only" in str(exc.value).lower()
