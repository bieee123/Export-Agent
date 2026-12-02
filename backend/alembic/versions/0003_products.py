"""products, fact sheet, and safe source storage

Revision ID: 0003_products
Revises: 0002_hardening
Create Date: 2026-12-02
"""
from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0003_products"
down_revision: str | None = "0002_hardening"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CURRENT_ORG = "nullif(current_setting('app.current_org_id', true), '')::uuid"
ADMIN = "current_setting('app.is_platform_admin', true) = 'true'"


def upgrade() -> None:
    op.create_table(
        "fact_field_definitions",
        sa.Column("field_key", sa.String(80), primary_key=True),
        sa.Column("label_id", sa.String(200), nullable=False),
        sa.Column("label_en", sa.String(200), nullable=False),
        sa.Column("data_type", sa.String(20), nullable=False),
        sa.Column("unit", sa.String(40), nullable=True),
        sa.Column("is_required_for_outreach", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("allow_in_messages", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("allow_in_first_touch", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("validation_rule", postgresql.JSONB(), nullable=True),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint(
            "data_type IN ('text','number','boolean','list','enum')",
            name="ck_fact_field_definitions_type",
        ),
    )

    op.create_table(
        "products",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("category", sa.String(80), nullable=True),
        sa.Column("hs_code_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("primary_website_url", sa.Text(), nullable=True),
        sa.Column("status", sa.String(30), nullable=False, server_default="draft"),
        sa.Column("current_snapshot_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint(
            "status IN ('draft','extracting','pending_confirmation','confirmed','archived')",
            name="ck_products_status",
        ),
    )
    op.create_index("ix_products_organization", "products", ["organization_id", "status"])

    op.create_table(
        "product_sources",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "product_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("products.id"),
            nullable=False,
        ),
        sa.Column("source_type", sa.String(30), nullable=False),
        sa.Column("url", sa.Text(), nullable=True),
        sa.Column("content_text", sa.Text(), nullable=True),
        sa.Column("content_hash", sa.String(64), nullable=True),
        sa.Column("http_status", sa.Integer(), nullable=True),
        sa.Column("robots_allowed", sa.Boolean(), nullable=True),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fetch_error", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint(
            "source_type IN ('website_page','uploaded_document','manual_entry')",
            name="ck_product_sources_type",
        ),
    )
    op.create_index("ix_product_sources_product", "product_sources", ["product_id"])

    op.create_table(
        "product_fact_fields",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "product_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("products.id"),
            nullable=False,
        ),
        sa.Column(
            "field_key",
            sa.String(80),
            sa.ForeignKey("fact_field_definitions.field_key"),
            nullable=False,
        ),
        sa.Column("value_text", sa.Text(), nullable=True),
        sa.Column("value_numeric", sa.Numeric(18, 6), nullable=True),
        sa.Column("value_json", postgresql.JSONB(), nullable=True),
        sa.Column("unit", sa.String(40), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="extracted"),
        sa.Column(
            "source_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("product_sources.id"),
            nullable=True,
        ),
        sa.Column("source_snippet", sa.Text(), nullable=True),
        sa.Column("extraction_confidence", sa.Numeric(3, 2), nullable=True),
        sa.Column(
            "llm_run_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("llm_runs.id"),
            nullable=True,
        ),
        sa.Column(
            "confirmed_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint(
            "product_id", "field_key", name="uq_product_fact_fields_product_key"
        ),
        sa.CheckConstraint(
            "status IN ('extracted','edited','confirmed','rejected','stale')",
            name="ck_product_fact_fields_status",
        ),
        sa.CheckConstraint(
            "status <> 'confirmed' OR (confirmed_by IS NOT NULL AND confirmed_at IS NOT NULL)",
            name="ck_product_fact_fields_confirmed",
        ),
    )
    op.create_index(
        "ix_product_fact_fields_product", "product_fact_fields", ["product_id", "status"]
    )

    op.create_table(
        "fact_sheet_snapshots",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "product_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("products.id"),
            nullable=False,
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("snapshot_json", postgresql.JSONB(), nullable=False),
        sa.Column("snapshot_hash", sa.String(64), nullable=False),
        sa.Column(
            "created_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint(
            "product_id", "version", name="uq_fact_sheet_snapshots_version"
        ),
    )
    op.create_foreign_key(
        "fk_products_current_snapshot",
        "products",
        "fact_sheet_snapshots",
        ["current_snapshot_id"],
        ["id"],
    )
    op.execute(
        "CREATE TRIGGER fact_sheet_snapshots_append_only "
        "BEFORE UPDATE OR DELETE ON fact_sheet_snapshots "
        "FOR EACH ROW EXECUTE FUNCTION reject_mutation();"
    )

    product_policy = f"{ADMIN} OR organization_id = {CURRENT_ORG}"
    op.execute("ALTER TABLE products ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE products FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY products_tenant ON products "
        f"USING ({product_policy}) WITH CHECK ({product_policy})"
    )

    child_policy = (
        f"{ADMIN} OR EXISTS (SELECT 1 FROM products p "
        f"WHERE p.id = product_id AND p.organization_id = {CURRENT_ORG})"
    )
    for table in ("product_sources", "product_fact_fields", "fact_sheet_snapshots"):
        op.execute(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {table} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY {table}_tenant ON {table} "
            f"USING ({child_policy}) WITH CHECK ({child_policy})"
        )

    op.execute("GRANT SELECT ON fact_field_definitions TO export_app")
    op.execute(
        "GRANT SELECT, INSERT, UPDATE, DELETE ON products, product_sources, "
        "product_fact_fields, fact_sheet_snapshots TO export_app"
    )

    definitions = sa.table(
        "fact_field_definitions",
        sa.column("field_key", sa.String),
        sa.column("label_id", sa.String),
        sa.column("label_en", sa.String),
        sa.column("data_type", sa.String),
        sa.column("unit", sa.String),
        sa.column("is_required_for_outreach", sa.Boolean),
        sa.column("allow_in_messages", sa.Boolean),
        sa.column("allow_in_first_touch", sa.Boolean),
        sa.column("validation_rule", postgresql.JSONB),
        sa.column("sort_order", sa.Integer),
        sa.column("description", sa.Text),
    )
    op.bulk_insert(
        definitions,
        [
            {
                "field_key": "product_name",
                "label_id": "Nama produk",
                "label_en": "Product name",
                "data_type": "text",
                "unit": None,
                "is_required_for_outreach": True,
                "allow_in_messages": True,
                "allow_in_first_touch": True,
                "validation_rule": None,
                "sort_order": 10,
                "description": None,
            },
            {
                "field_key": "material",
                "label_id": "Bahan",
                "label_en": "Material",
                "data_type": "enum",
                "unit": None,
                "is_required_for_outreach": True,
                "allow_in_messages": True,
                "allow_in_first_touch": True,
                "validation_rule": {
                    "values": ["coconut_shell", "sawdust", "wood", "other"]
                },
                "sort_order": 20,
                "description": None,
            },
            {
                "field_key": "shape_size",
                "label_id": "Bentuk dan ukuran",
                "label_en": "Shape and size",
                "data_type": "text",
                "unit": "mm",
                "is_required_for_outreach": True,
                "allow_in_messages": True,
                "allow_in_first_touch": True,
                "validation_rule": None,
                "sort_order": 30,
                "description": None,
            },
            {
                "field_key": "packaging",
                "label_id": "Kemasan",
                "label_en": "Packaging",
                "data_type": "text",
                "unit": None,
                "is_required_for_outreach": True,
                "allow_in_messages": True,
                "allow_in_first_touch": True,
                "validation_rule": None,
                "sort_order": 40,
                "description": None,
            },
            {
                "field_key": "moq_kg",
                "label_id": "MOQ (kg)",
                "label_en": "MOQ (kg)",
                "data_type": "number",
                "unit": "kg",
                "is_required_for_outreach": True,
                "allow_in_messages": True,
                "allow_in_first_touch": True,
                "validation_rule": None,
                "sort_order": 50,
                "description": None,
            },
            {
                "field_key": "origin_country",
                "label_id": "Negara asal",
                "label_en": "Origin country",
                "data_type": "text",
                "unit": None,
                "is_required_for_outreach": True,
                "allow_in_messages": True,
                "allow_in_first_touch": True,
                "validation_rule": None,
                "sort_order": 60,
                "description": "Default Indonesia",
            },
            {
                "field_key": "origin_port",
                "label_id": "Pelabuhan asal",
                "label_en": "Origin port",
                "data_type": "text",
                "unit": None,
                "is_required_for_outreach": False,
                "allow_in_messages": True,
                "allow_in_first_touch": False,
                "validation_rule": None,
                "sort_order": 70,
                "description": None,
            },
            {
                "field_key": "ash_content_pct",
                "label_id": "Kadar abu",
                "label_en": "Ash content",
                "data_type": "number",
                "unit": "%",
                "is_required_for_outreach": False,
                "allow_in_messages": True,
                "allow_in_first_touch": True,
                "validation_rule": {"min": 0, "max": 100},
                "sort_order": 80,
                "description": None,
            },
            {
                "field_key": "moisture_pct",
                "label_id": "Kadar air",
                "label_en": "Moisture",
                "data_type": "number",
                "unit": "%",
                "is_required_for_outreach": False,
                "allow_in_messages": True,
                "allow_in_first_touch": True,
                "validation_rule": {"min": 0, "max": 100},
                "sort_order": 90,
                "description": None,
            },
            {
                "field_key": "fixed_carbon_pct",
                "label_id": "Fixed carbon",
                "label_en": "Fixed carbon",
                "data_type": "number",
                "unit": "%",
                "is_required_for_outreach": False,
                "allow_in_messages": True,
                "allow_in_first_touch": True,
                "validation_rule": {"min": 0, "max": 100},
                "sort_order": 100,
                "description": None,
            },
            {
                "field_key": "calorific_value_kcal_kg",
                "label_id": "Nilai kalori",
                "label_en": "Calorific value",
                "data_type": "number",
                "unit": "kcal/kg",
                "is_required_for_outreach": False,
                "allow_in_messages": True,
                "allow_in_first_touch": True,
                "validation_rule": {"min": 0},
                "sort_order": 110,
                "description": None,
            },
            {
                "field_key": "burn_time_min",
                "label_id": "Waktu bakar",
                "label_en": "Burn time",
                "data_type": "number",
                "unit": "menit",
                "is_required_for_outreach": False,
                "allow_in_messages": True,
                "allow_in_first_touch": True,
                "validation_rule": {"min": 0},
                "sort_order": 120,
                "description": "Kondisi uji harus tercatat",
            },
            {
                "field_key": "certifications",
                "label_id": "Sertifikasi",
                "label_en": "Certifications",
                "data_type": "list",
                "unit": None,
                "is_required_for_outreach": False,
                "allow_in_messages": True,
                "allow_in_first_touch": False,
                "validation_rule": None,
                "sort_order": 130,
                "description": "Klaim butuh dokumen berlaku",
            },
            {
                "field_key": "capacity_ton_month",
                "label_id": "Kapasitas per bulan",
                "label_en": "Capacity per month",
                "data_type": "number",
                "unit": "ton",
                "is_required_for_outreach": False,
                "allow_in_messages": True,
                "allow_in_first_touch": False,
                "validation_rule": {"min": 0},
                "sort_order": 140,
                "description": None,
            },
            {
                "field_key": "lead_time_days",
                "label_id": "Lead time",
                "label_en": "Lead time",
                "data_type": "number",
                "unit": "hari",
                "is_required_for_outreach": False,
                "allow_in_messages": True,
                "allow_in_first_touch": False,
                "validation_rule": {"min": 0},
                "sort_order": 150,
                "description": "Komitmen, hati-hati",
            },
            {
                "field_key": "sample_policy",
                "label_id": "Kebijakan sample",
                "label_en": "Sample policy",
                "data_type": "text",
                "unit": None,
                "is_required_for_outreach": False,
                "allow_in_messages": True,
                "allow_in_first_touch": False,
                "validation_rule": None,
                "sort_order": 160,
                "description": None,
            },
            {
                "field_key": "incoterms_offered",
                "label_id": "Incoterms",
                "label_en": "Incoterms",
                "data_type": "list",
                "unit": None,
                "is_required_for_outreach": False,
                "allow_in_messages": False,
                "allow_in_first_touch": False,
                "validation_rule": None,
                "sort_order": 170,
                "description": "Eskalasi ke manusia",
            },
            {
                "field_key": "payment_terms_accepted",
                "label_id": "Syarat pembayaran",
                "label_en": "Payment terms",
                "data_type": "list",
                "unit": None,
                "is_required_for_outreach": False,
                "allow_in_messages": False,
                "allow_in_first_touch": False,
                "validation_rule": None,
                "sort_order": 180,
                "description": "Eskalasi ke manusia",
            },
            {
                "field_key": "price_indicative_usd_per_ton",
                "label_id": "Harga indikatif",
                "label_en": "Indicative price",
                "data_type": "number",
                "unit": "USD/ton",
                "is_required_for_outreach": False,
                "allow_in_messages": False,
                "allow_in_first_touch": False,
                "validation_rule": {"min": 0},
                "sort_order": 190,
                "description": "Hanya dipakai seller",
            },
        ],
    )


def downgrade() -> None:
    op.drop_constraint("fk_products_current_snapshot", "products", type_="foreignkey")
    op.drop_table("fact_sheet_snapshots")
    op.drop_table("product_fact_fields")
    op.drop_table("product_sources")
    op.drop_table("products")
    op.drop_table("fact_field_definitions")
