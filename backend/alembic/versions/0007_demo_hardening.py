"""demo retention and consent constraints

Revision ID: 0007_demo_hardening
Revises: 0006_demo
Create Date: 2026-12-02
"""
from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0007_demo_hardening"
down_revision: str | None = "0006_demo"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_check_constraint(
        "ck_demo_requests_email_consent",
        "demo_requests",
        "marketing_consent OR contact_email IS NULL",
    )
    op.create_index("ix_demo_requests_expires", "demo_requests", ["expires_at"])


def downgrade() -> None:
    op.drop_index("ix_demo_requests_expires", table_name="demo_requests")
    op.drop_constraint(
        "ck_demo_requests_email_consent", "demo_requests", type_="check"
    )
