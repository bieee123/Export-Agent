from __future__ import annotations

import hashlib
import hmac
from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import get_settings
from app.core.audit.models import AuditLog


def hash_ip(ip: str | None) -> str | None:
    if not ip:
        return None
    key = get_settings().secret_key.encode()
    return hmac.new(key, ip.encode(), hashlib.sha256).hexdigest()


async def write_audit(
    session: AsyncSession,
    *,
    actor_user_id: UUID | None,
    actor_type: str,
    organization_id: UUID | None,
    action: str,
    entity_type: str,
    entity_id: UUID | None = None,
    before: dict[str, Any] | None = None,
    after: dict[str, Any] | None = None,
    ip: str | None = None,
) -> AuditLog:
    row = AuditLog(
        actor_user_id=actor_user_id,
        actor_type=actor_type,
        organization_id=organization_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        before_json=before,
        after_json=after,
        ip_hash=hash_ip(ip),
    )
    session.add(row)
    await session.flush()
    return row
