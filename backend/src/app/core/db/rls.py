from __future__ import annotations

from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession


async def set_tenant_context(
    session: AsyncSession,
    *,
    user_id: UUID,
    organization_id: UUID | None,
    role: str,
) -> None:
    """Set transaction-local RLS context. Never use session-level settings."""
    values = {
        "user_id": str(user_id),
        "org_id": str(organization_id) if organization_id else "",
        "role": role,
        "is_admin": "true" if role == "platform_admin" else "false",
    }
    await session.execute(
        text(
            """
            SELECT set_config('app.current_user_id', :user_id, true),
                   set_config('app.current_org_id', :org_id, true),
                   set_config('app.current_role', :role, true),
                   set_config('app.is_platform_admin', :is_admin, true)
            """
        ),
        values,
    )
