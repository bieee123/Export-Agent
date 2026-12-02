from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CreateProductRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    website_url: str | None = Field(default=None, max_length=2000)


class ProductSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    status: str
    primary_website_url: str | None
    current_snapshot_id: UUID | None
    created_at: datetime


class FactFieldResponse(BaseModel):
    id: UUID | None
    field_key: str
    label_id: str
    label_en: str
    data_type: str
    unit: str | None
    is_required_for_outreach: bool
    allow_in_messages: bool
    allow_in_first_touch: bool
    value_text: str | None
    value_numeric: Decimal | None
    value_json: Any | None
    status: str
    source_snippet: str | None
    extraction_confidence: Decimal | None


class ProductDetailResponse(BaseModel):
    product: ProductSummary
    fields: list[FactFieldResponse]


class ConfirmFieldRequest(BaseModel):
    value_text: str | None = Field(default=None, max_length=2000)
    value_numeric: Decimal | None = None
    value_json: Any | None = None
    unit: str | None = Field(default=None, max_length=40)


class SnapshotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    version: int
    snapshot_hash: str
    created_at: datetime
