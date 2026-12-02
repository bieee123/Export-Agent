"""market data and deterministic scoring

Revision ID: 0005_markets
Revises: 0004_eval
Create Date: 2026-12-02
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0005_markets"
down_revision: str | None = "0004_eval"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CURRENT_ORG = "nullif(current_setting('app.current_org_id', true), '')::uuid"
ADMIN = "current_setting('app.is_platform_admin', true) = 'true'"


def upgrade() -> None:
    op.create_table(
        "countries",
        sa.Column("iso2", sa.String(2), primary_key=True),
        sa.Column("iso3", sa.String(3), nullable=False, unique=True),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("region", sa.String(80), nullable=True),
        sa.Column("default_language", sa.String(20), nullable=True),
        sa.Column("is_active_for_outreach", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("outreach_rule_note", sa.Text(), nullable=True),
        sa.Column("legal_reviewed_at", sa.Date(), nullable=True),
        sa.Column("legal_review_ref", sa.String(200), nullable=True),
    )

    op.create_table(
        "hs_codes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("code", sa.String(20), nullable=False, unique=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("level", sa.SmallInteger(), nullable=False, server_default="6"),
        sa.Column("parent_code", sa.String(20), nullable=True),
        sa.Column("hs_revision", sa.String(20), nullable=True),
    )

    op.create_table(
        "trade_stats",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("hs_code_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("hs_codes.id"), nullable=False),
        sa.Column("importer_country", sa.String(2), sa.ForeignKey("countries.iso2"), nullable=False),
        sa.Column("exporter_country", sa.String(2), sa.ForeignKey("countries.iso2"), nullable=True),
        sa.Column("year", sa.SmallInteger(), nullable=False),
        sa.Column("flow", sa.String(10), nullable=False, server_default="import"),
        sa.Column("value_usd", sa.Numeric(20, 2), nullable=True),
        sa.Column("quantity", sa.Numeric(20, 6), nullable=True),
        sa.Column("quantity_unit", sa.String(20), nullable=True),
        sa.Column("source", sa.String(30), nullable=False),
        sa.Column("source_ref", sa.String(200), nullable=True),
        sa.Column("source_file_name", sa.String(200), nullable=True),
        sa.Column("imported_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("imported_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint(
            "hs_code_id", "importer_country", "exporter_country", "year", "flow", "source",
            name="uq_trade_stats_key",
        ),
    )
    op.create_index("ix_trade_stats_lookup", "trade_stats", ["hs_code_id", "importer_country", "year"])

    op.create_table(
        "country_trade_barriers",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("country_code", sa.String(2), sa.ForeignKey("countries.iso2"), nullable=False),
        sa.Column("hs_code_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("hs_codes.id"), nullable=True),
        sa.Column("barrier_type", sa.String(30), nullable=False),
        sa.Column("tariff_rate_pct", sa.Numeric(6, 2), nullable=True),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("source_url", sa.Text(), nullable=False),
        sa.Column("verified_at", sa.Date(), nullable=True),
        sa.Column("valid_from", sa.Date(), nullable=True),
        sa.Column("valid_to", sa.Date(), nullable=True),
        sa.Column("entered_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
    )

    op.create_table(
        "country_logistics_profiles",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("origin_country", sa.String(2), sa.ForeignKey("countries.iso2"), nullable=False),
        sa.Column("destination_country", sa.String(2), sa.ForeignKey("countries.iso2"), nullable=False),
        sa.Column("distance_km", sa.Integer(), nullable=True),
        sa.Column("typical_transit_days", sa.Integer(), nullable=True),
        sa.Column("indicative_freight_usd_per_ton", sa.Numeric(10, 2), nullable=True),
        sa.Column("main_ports", sa.Text(), nullable=True),
        sa.Column("source_note", sa.Text(), nullable=True),
        sa.Column("updated_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.UniqueConstraint("origin_country", "destination_country", name="uq_logistics_origin_destination"),
    )

    op.create_table(
        "scoring_versions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("version", sa.String(20), nullable=False, unique=True),
        sa.Column("weights", postgresql.JSONB(), nullable=False),
        sa.Column("normalization", postgresql.JSONB(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "market_score_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=True),
        sa.Column("product_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("products.id"), nullable=True),
        sa.Column("hs_code_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("hs_codes.id"), nullable=False),
        sa.Column("scoring_version_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("scoring_versions.id"), nullable=False),
        sa.Column("fact_sheet_snapshot_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("context", sa.String(20), nullable=False),
        sa.Column("params", postgresql.JSONB(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="queued"),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('queued','running','completed','failed')", name="ck_score_runs_status"),
    )
    op.create_index("ix_score_runs_org", "market_score_runs", ["organization_id", "created_at"])

    op.create_table(
        "market_scores",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("run_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("market_score_runs.id"), nullable=False),
        sa.Column("country_code", sa.String(2), sa.ForeignKey("countries.iso2"), nullable=False),
        sa.Column("score_total", sa.Numeric(5, 2), nullable=False),
        sa.Column("rank", sa.Integer(), nullable=False),
        sa.Column("confidence", sa.String(10), nullable=False),
        sa.Column("factor_breakdown", postgresql.JSONB(), nullable=False),
        sa.Column("data_gaps", postgresql.JSONB(), nullable=True),
        sa.Column("explanation_text", sa.Text(), nullable=True),
        sa.Column("outreach_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("run_id", "country_code", name="uq_market_scores_run_country"),
        sa.CheckConstraint("score_total BETWEEN 0 AND 100", name="ck_market_scores_total"),
    )

    run_policy = f"{ADMIN} OR organization_id = {CURRENT_ORG}"
    op.execute("ALTER TABLE market_score_runs ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE market_score_runs FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY market_score_runs_tenant ON market_score_runs "
        f"USING ({run_policy}) WITH CHECK ({run_policy})"
    )
    score_policy = (
        f"{ADMIN} OR EXISTS (SELECT 1 FROM market_score_runs r "
        f"WHERE r.id = run_id AND r.organization_id = {CURRENT_ORG})"
    )
    op.execute("ALTER TABLE market_scores ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE market_scores FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY market_scores_tenant ON market_scores "
        f"USING ({score_policy}) WITH CHECK ({score_policy})"
    )

    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON countries, hs_codes, trade_stats TO export_app")
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON country_trade_barriers, country_logistics_profiles TO export_app")
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON scoring_versions, market_score_runs, market_scores TO export_app")


def downgrade() -> None:
    op.drop_table("market_scores")
    op.drop_table("market_score_runs")
    op.drop_table("scoring_versions")
    op.drop_table("country_logistics_profiles")
    op.drop_table("country_trade_barriers")
    op.drop_table("trade_stats")
    op.drop_table("hs_codes")
    op.drop_table("countries")
