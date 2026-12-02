"""public demo requests

Revision ID: 0006_demo
Revises: 0005_markets
Create Date: 2026-12-02
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0006_demo"
down_revision: str | None = "0005_markets"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "demo_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("website_url", sa.Text(), nullable=False),
        sa.Column("domain", sa.String(255), nullable=False),
        sa.Column("ip_hash", sa.String(64), nullable=False),
        sa.Column("ua_hash", sa.String(64), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="queued"),
        sa.Column("product_guess", postgresql.JSONB(), nullable=True),
        sa.Column(
            "hs_code_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("hs_codes.id"),
            nullable=True,
        ),
        sa.Column("top_countries", postgresql.JSONB(), nullable=True),
        sa.Column("buyer_preview", postgresql.JSONB(), nullable=True),
        sa.Column("llm_cost_usd", sa.Numeric(18, 6), nullable=True),
        sa.Column("contact_email", postgresql.CITEXT(), nullable=True),
        sa.Column("marketing_consent", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "converted_organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id"),
            nullable=True,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("cached", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "status IN ('queued','running','completed','failed','blocked')",
            name="ck_demo_requests_status",
        ),
    )
    op.create_index("ix_demo_requests_domain_created", "demo_requests", ["domain", "created_at"])
    op.create_index("ix_demo_requests_ip_created", "demo_requests", ["ip_hash", "created_at"])
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON demo_requests TO export_app")


def downgrade() -> None:
    op.drop_table("demo_requests")
