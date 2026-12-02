from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class BudgetResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    scope: str
    organization_id: UUID | None
    period: str
    period_start: date
    limit_usd: Decimal
    spent_usd: Decimal
    is_killed: bool


class LlmRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    purpose: str
    provider: str
    model: str
    input_tokens: int | None
    output_tokens: int | None
    cost_usd: Decimal | None
    status: str
    error: str | None
    created_at: datetime


class KillSwitchRequest(BaseModel):
    is_killed: bool
