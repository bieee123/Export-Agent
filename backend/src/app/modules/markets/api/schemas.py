from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class MarketRunRequest(BaseModel):
    product_id: UUID
    hs_code: str = Field(min_length=2, max_length=20)
    country_codes: list[str] | None = None


class MarketScoreResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    country_code: str
    score_total: Decimal
    rank: int
    confidence: str
    factor_breakdown: dict[str, Any]
    data_gaps: dict[str, Any] | None
    explanation_text: str | None
    outreach_enabled: bool


class MarketRunResponse(BaseModel):
    id: UUID
    product_id: UUID | None
    status: str
    context: str
    created_at: datetime
    scores: list[MarketScoreResponse]


class HsCodeOption(BaseModel):
    code: str
    description: str


class CountryOption(BaseModel):
    iso2: str
    name: str
    is_active_for_outreach: bool
