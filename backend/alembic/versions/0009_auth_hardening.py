"""auth lookup hardening

Revision ID: 0009_auth_hardening
Revises: 0008_better_auth
Create Date: 2026-12-03
"""
from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0009_auth_hardening"
down_revision: str | None = "0008_better_auth"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute(
        """
        CREATE OR REPLACE FUNCTION auth_find_business_user(p_email citext)
        RETURNS TABLE (
            id uuid,
            organization_id uuid,
            email citext,
            role text,
            status text
        )
        LANGUAGE sql
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
            SELECT u.id, u.organization_id, u.email, u.role, u.status
            FROM users u
            WHERE u.email = p_email
            LIMIT 1;
        $$;
        """
    )
    op.execute("REVOKE ALL ON FUNCTION auth_find_business_user(citext) FROM PUBLIC")
    op.execute(
        "GRANT EXECUTE ON FUNCTION auth_find_business_user(citext) TO export_app"
    )
    op.execute("REVOKE EXECUTE ON FUNCTION auth_find_user(citext) FROM export_app")


def downgrade() -> None:
    op.execute("GRANT EXECUTE ON FUNCTION auth_find_user(citext) TO export_app")
    op.execute("REVOKE ALL ON FUNCTION auth_find_business_user(citext) FROM export_app")
    op.execute("DROP FUNCTION IF EXISTS auth_find_business_user(citext)")
