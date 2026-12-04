from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import CITEXT, JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db.base import Base


class DemoRequest(Base):
    __tablename__ = "demo_requests"
    __table_args__ = (
        CheckConstraint(
            "status IN ('queued','running','completed','failed','blocked')",
            name="ck_demo_requests_status",
        ),
        CheckConstraint(
            "marketing_consent OR contact_email IS NULL",
            name="ck_demo_requests_email_consent",
        ),
        Index("ix_demo_requests_domain_created", "domain", "created_at"),
        Index("ix_demo_requests_ip_created", "ip_hash", "created_at"),
        Index("ix_demo_requests_expires", "expires_at"),
    )

    id: Mapped[UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid4)
    website_url: Mapped[str] = mapped_column(Text, nullable=False)
    domain: Mapped[str] = mapped_column(String(255), nullable=False)
    ip_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    ua_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="queued")
    product_guess: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    hs_code_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("hs_codes.id"), nullable=True
    )
    top_countries: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)
    country_scores: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)
    buyer_preview: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)
    llm_cost_usd: Mapped[Decimal | None] = mapped_column(Numeric(18, 6), nullable=True)
    contact_email: Mapped[str | None] = mapped_column(CITEXT, nullable=True)
    marketing_consent: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    converted_organization_id: Mapped[UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("organizations.id"), nullable=True
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    cached: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
