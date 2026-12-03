from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID, uuid4

import jwt

from app.config.settings import get_settings

ALGORITHM = "HS256"


def create_bridge_token(
    *,
    user_id: UUID,
    organization_id: UUID | None,
    role: str,
    email: str,
    status: str,
    expires_minutes: int = 5,
) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "org": str(organization_id) if organization_id else None,
        "role": role,
        "email": email,
        "status": status,
        "iat": now,
        "exp": now + timedelta(minutes=expires_minutes),
        "jti": str(uuid4()),
    }
    return jwt.encode(payload, settings.auth_bridge_secret, algorithm=ALGORITHM)


def decode_bridge_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    return jwt.decode(token, settings.auth_bridge_secret, algorithms=[ALGORITHM])
