"""harden app role privileges

Revision ID: 0002_hardening
Revises: 0001_initial
Create Date: 2026-12-02
"""
from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0002_hardening"
down_revision: str | None = "0001_initial"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("REVOKE ALL ON TABLE alembic_version FROM export_app")


def downgrade() -> None:
    op.execute("GRANT SELECT ON TABLE alembic_version TO export_app")
