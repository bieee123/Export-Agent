from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.operator.repo import audit_repo


async def list_audit_logs(session: AsyncSession, limit: int = 50):
    return await audit_repo.list_recent(session, limit=limit)
