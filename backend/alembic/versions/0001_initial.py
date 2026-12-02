"""initial identity, audit, and LLM budget schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-02
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS citext")

    op.create_table(
        "organizations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("legal_name", sa.String(200), nullable=True),
        sa.Column("country_code", sa.String(2), nullable=False, server_default="ID"),
        sa.Column("website_url", sa.Text(), nullable=True),
        sa.Column("business_registration_no", sa.String(100), nullable=True),
        sa.Column("contact_email", postgresql.CITEXT(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("stage", sa.String(20), nullable=False, server_default="pilot"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint(
            "status IN ('pending','verified','rejected','suspended')",
            name="ck_organizations_status",
        ),
        sa.CheckConstraint("stage IN ('pilot','paid')", name="ck_organizations_stage"),
    )
    op.create_index("ix_organizations_status", "organizations", ["status"])

    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id"),
            nullable=True,
        ),
        sa.Column("email", postgresql.CITEXT(), nullable=False, unique=True),
        sa.Column("password_hash", sa.Text(), nullable=True),
        sa.Column("role", sa.String(30), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="invited"),
        sa.Column("mfa_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("locale", sa.String(10), nullable=False, server_default="id"),
        sa.Column("last_login_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint(
            "role IN ('platform_admin','seller_owner','seller_member')",
            name="ck_users_role",
        ),
        sa.CheckConstraint(
            "status IN ('invited','active','disabled')", name="ck_users_status"
        ),
    )
    op.create_index("ix_users_organization_id", "users", ["organization_id"])

    op.create_table(
        "seller_verifications",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column("check_type", sa.String(40), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="pending"),
        sa.Column("evidence_path", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "checked_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint(
            "organization_id", "check_type", name="uq_seller_verifications_org_type"
        ),
        sa.CheckConstraint(
            "check_type IN ('nib','website_ownership','business_address',"
            "'export_history','owner_identity','other')",
            name="ck_seller_verifications_type",
        ),
        sa.CheckConstraint(
            "status IN ('pending','passed','failed','waived')",
            name="ck_seller_verifications_status",
        ),
    )
    op.create_index(
        "ix_seller_verifications_organization_id",
        "seller_verifications",
        ["organization_id"],
    )

    op.create_table(
        "audit_logs",
        sa.Column("id", sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column(
            "actor_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
        sa.Column("actor_type", sa.String(32), nullable=False),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id"),
            nullable=True,
        ),
        sa.Column("action", sa.String(100), nullable=False),
        sa.Column("entity_type", sa.String(100), nullable=False),
        sa.Column("entity_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("before_json", postgresql.JSONB(), nullable=True),
        sa.Column("after_json", postgresql.JSONB(), nullable=True),
        sa.Column("ip_hash", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint(
            "actor_type IN ('user','system','ai_agent')", name="ck_audit_logs_actor_type"
        ),
    )
    op.create_index("ix_audit_logs_entity", "audit_logs", ["entity_type", "entity_id"])
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"])

    op.create_table(
        "llm_runs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id"),
            nullable=True,
        ),
        sa.Column("purpose", sa.String(50), nullable=False),
        sa.Column("prompt_version_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("provider", sa.String(50), nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("entity_type", sa.String(100), nullable=True),
        sa.Column("entity_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("cost_usd", sa.Numeric(18, 6), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(30), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("input_hash", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint(
            "status IN ('success','error','blocked_by_budget','schema_invalid')",
            name="ck_llm_runs_status",
        ),
    )
    op.create_index("ix_llm_runs_purpose_created", "llm_runs", ["purpose", "created_at"])
    op.create_index("ix_llm_runs_organization", "llm_runs", ["organization_id"])

    op.create_table(
        "budget_limits",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("scope", sa.String(20), nullable=False),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id"),
            nullable=True,
        ),
        sa.Column("period", sa.String(20), nullable=False),
        sa.Column("period_start", sa.Date(), nullable=False),
        sa.Column("limit_usd", sa.Numeric(18, 6), nullable=False),
        sa.Column("spent_usd", sa.Numeric(18, 6), nullable=False, server_default="0"),
        sa.Column("is_killed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint(
            "scope IN ('global','organization','demo')", name="ck_budget_scope"
        ),
        sa.CheckConstraint("period IN ('daily','monthly')", name="ck_budget_period"),
    )
    op.create_index(
        "ix_budget_limits_lookup",
        "budget_limits",
        ["period", "period_start", "organization_id"],
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION reject_mutation()
        RETURNS trigger
        LANGUAGE plpgsql
        AS $$
        BEGIN
            RAISE EXCEPTION 'append-only table: %', TG_TABLE_NAME;
        END;
        $$;
        """
    )
    op.execute(
        "CREATE TRIGGER audit_logs_append_only BEFORE UPDATE OR DELETE ON audit_logs "
        "FOR EACH ROW EXECUTE FUNCTION reject_mutation();"
    )
    op.execute(
        "CREATE TRIGGER llm_runs_append_only BEFORE UPDATE OR DELETE ON llm_runs "
        "FOR EACH ROW EXECUTE FUNCTION reject_mutation();"
    )

    op.execute(
        """
        CREATE OR REPLACE FUNCTION auth_find_user(p_email citext)
        RETURNS TABLE (
            id uuid,
            organization_id uuid,
            email citext,
            password_hash text,
            role text,
            status text
        )
        LANGUAGE sql
        SECURITY DEFINER
        SET search_path = public, pg_temp
        AS $$
            SELECT u.id, u.organization_id, u.email, u.password_hash, u.role, u.status
            FROM users u
            WHERE u.email = p_email
            LIMIT 1;
        $$;
        """
    )
    op.execute("REVOKE ALL ON FUNCTION auth_find_user(citext) FROM PUBLIC")

    tenant_policy = (
        "current_setting('app.is_platform_admin', true) = 'true' OR "
        "organization_id = nullif(current_setting('app.current_org_id', true), '')::uuid"
    )
    for table in (
        "users",
        "seller_verifications",
        "audit_logs",
        "llm_runs",
        "budget_limits",
    ):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY {table}_tenant ON {table} "
            f"USING ({tenant_policy}) WITH CHECK ({tenant_policy})"
        )

    org_policy = (
        "current_setting('app.is_platform_admin', true) = 'true' OR "
        "id = nullif(current_setting('app.current_org_id', true), '')::uuid"
    )
    op.execute("ALTER TABLE organizations ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE organizations FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY organizations_tenant ON organizations "
        f"USING ({org_policy}) WITH CHECK ({org_policy})"
    )

    op.execute("GRANT USAGE ON SCHEMA public TO export_app")
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO export_app"
    )
    op.execute("GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO export_app")
    op.execute("REVOKE ALL ON TABLE alembic_version FROM export_app")
    op.execute("GRANT EXECUTE ON FUNCTION auth_find_user(citext) TO export_app")


def downgrade() -> None:
    for table in (
        "budget_limits",
        "llm_runs",
        "audit_logs",
        "seller_verifications",
        "users",
        "organizations",
    ):
        op.drop_table(table)
    op.execute("DROP FUNCTION IF EXISTS auth_find_user(citext)")
    op.execute("DROP FUNCTION IF EXISTS reject_mutation()")
