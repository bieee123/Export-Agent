from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DemoPilotRequest(BaseModel):
    email: str = Field(
        min_length=5,
        max_length=320,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    )
    marketing_consent: bool


class DemoPilotResponse(BaseModel):
    status: str


class DemoRequestCreate(BaseModel):
    website_url: str = Field(min_length=8, max_length=2048)
    captcha_token: str | None = Field(default=None, max_length=2048)
    consent: bool


class DemoRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    status: str
    website_url: str
    domain: str
    product_guess: dict[str, Any] | None
    top_countries: list[Any] | None
    buyer_preview: list[Any] | None
    error: str | None
    cached: bool
    created_at: datetime
    expires_at: datetime


class DemoSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    domain: str
    status: str
    product_guess: dict[str, Any] | None
    top_countries: list[Any] | None
    created_at: datetime


class DemoDetailResponse(DemoRequestResponse):
    country_scores: list[Any] | None
