"""demo full country scores

Revision ID: 0010_demo_scores
Revises: 0009_auth_hardening
Create Date: 2026-12-04
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0010_demo_scores"
down_revision: str | None = "0009_auth_hardening"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "demo_requests",
        sa.Column("country_scores", postgresql.JSONB(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("demo_requests", "country_scores")
