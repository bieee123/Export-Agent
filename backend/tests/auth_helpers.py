from __future__ import annotations

from uuid import UUID

from sqlalchemy import create_engine, text

from app.config.settings import get_settings
from app.core.security.tokens import create_bridge_token


def auth_headers(email: str) -> dict[str, str]:
    engine = create_engine(get_settings().admin_database_url)
    with engine.connect() as connection:
        row = connection.execute(
            text(
                "SELECT id, organization_id, role, status, email::text AS email "
                "FROM users WHERE email = :email"
            ),
            {"email": email},
        ).one()
    token = create_bridge_token(
        user_id=UUID(str(row.id)),
        organization_id=UUID(str(row.organization_id)) if row.organization_id else None,
        role=row.role,
        email=row.email,
        status=row.status,
    )
    engine.dispose()
    return {"authorization": f"Bearer {token}"}
