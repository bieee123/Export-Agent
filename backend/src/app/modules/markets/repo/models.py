from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    SmallInteger,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base


class Country(Base):
    __tablename__ = "countries"

    iso2: Mapped[str] = mapped_column(String(2), primary_key=True)
    iso3: Mapped[str] = mapped_column(String(3), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    region: Mapped[str | None] = mapped_column(String(80), nullable=True)
    default_language: Mapped[str | None] = mapped_column(String(20), nullable=True)
    is_active_for_outreach: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    outreach_rule_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    legal_reviewed_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    legal_review_ref: Mapped[str | None] = mapped_column(String(200), nullable=True)


class HsCode(Base):
    __tablename__ = "hs_codes"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    code: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    level: Mapped[int] = mapped_column(SmallInteger, nullable=False, default=6)
    parent_code: Mapped[str | None] = mapped_column(String(20), nullable=True)
    hs_revision: Mapped[str | None] = mapped_column(String(20), nullable=True)


class TradeStat(Base):
    __tablename__ = "trade_stats"
    __table_args__ = (
        UniqueConstraint(
            "hs_code_id",
            "importer_country",
            "exporter_country",
            "year",
            "flow",
            "source",
            name="uq_trade_stats_key",
        ),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    hs_code_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("hs_codes.id"), nullable=False
    )
    importer_country: Mapped[str] = mapped_column(
        String(2), ForeignKey("countries.iso2"), nullable=False
    )
    exporter_country: Mapped[str | None] = mapped_column(
        String(2), ForeignKey("countries.iso2"), nullable=True
    )
    year: Mapped[int] = mapped_column(SmallInteger, nullable=False)
    flow: Mapped[str] = mapped_column(String(10), nullable=False, default="import")
    value_usd: Mapped[Decimal | None] = mapped_column(Numeric(20, 2), nullable=True)
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(20, 6), nullable=True)
    quantity_unit: Mapped[str | None] = mapped_column(String(20), nullable=True)
    source: Mapped[str] = mapped_column(String(30), nullable=False)
    source_ref: Mapped[str | None] = mapped_column(String(200), nullable=True)
    source_file_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    imported_by: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    imported_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class CountryTradeBarrier(Base):
    __tablename__ = "country_trade_barriers"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    country_code: Mapped[str] = mapped_column(
        String(2), ForeignKey("countries.iso2"), nullable=False
    )
    hs_code_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("hs_codes.id"), nullable=True
    )
    barrier_type: Mapped[str] = mapped_column(String(30), nullable=False)
    tariff_rate_pct: Mapped[Decimal | None] = mapped_column(Numeric(6, 2), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    verified_at: Mapped[date | None] = mapped_column(Date, nullable=True)
    valid_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    valid_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    entered_by: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )


class CountryLogisticsProfile(Base):
    __tablename__ = "country_logistics_profiles"
    __table_args__ = (
        UniqueConstraint(
            "origin_country", "destination_country", name="uq_logistics_origin_destination"
        ),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    origin_country: Mapped[str] = mapped_column(
        String(2), ForeignKey("countries.iso2"), nullable=False
    )
    destination_country: Mapped[str] = mapped_column(
        String(2), ForeignKey("countries.iso2"), nullable=False
    )
    distance_km: Mapped[int | None] = mapped_column(Integer, nullable=True)
    typical_transit_days: Mapped[int | None] = mapped_column(Integer, nullable=True)
    indicative_freight_usd_per_ton: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2), nullable=True
    )
    main_ports: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_by: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )


class ScoringVersion(Base):
    __tablename__ = "scoring_versions"

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    version: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    weights: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    normalization: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_by: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class MarketScoreRun(Base):
    __tablename__ = "market_score_runs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('queued','running','completed','failed')", name="ck_score_runs_status"
        ),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    organization_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("organizations.id"), nullable=True
    )
    product_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("products.id"), nullable=True
    )
    hs_code_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("hs_codes.id"), nullable=False
    )
    scoring_version_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("scoring_versions.id"), nullable=False
    )
    fact_sheet_snapshot_id: Mapped[UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    context: Mapped[str] = mapped_column(String(20), nullable=False)
    params: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="queued")
    created_by: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class MarketScore(Base):
    __tablename__ = "market_scores"
    __table_args__ = (
        UniqueConstraint("run_id", "country_code", name="uq_market_scores_run_country"),
        CheckConstraint("score_total BETWEEN 0 AND 100", name="ck_market_scores_total"),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    run_id: Mapped[UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("market_score_runs.id"), nullable=False
    )
    country_code: Mapped[str] = mapped_column(
        String(2), ForeignKey("countries.iso2"), nullable=False
    )
    score_total: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    rank: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence: Mapped[str] = mapped_column(String(10), nullable=False)
    factor_breakdown: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)
    data_gaps: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    explanation_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    outreach_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
