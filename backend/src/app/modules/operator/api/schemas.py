from __future__ import annotations

from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class VerificationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    check_type: str
    status: str
    notes: str | None
    checked_at: datetime | None


class SellerResponse(BaseModel):
    id: UUID
    name: str
    country_code: str
    status: str
    stage: str
    user_count: int
    verifications: list[VerificationResponse]


class VerificationUpdateRequest(BaseModel):
    status: Literal["pending", "passed", "failed", "waived"]
    notes: str | None = Field(default=None, max_length=2000)


class AuditLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    actor_user_id: UUID | None
    actor_type: str
    organization_id: UUID | None
    action: str
    entity_type: str
    entity_id: UUID | None
    before_json: dict[str, Any] | None
    after_json: dict[str, Any] | None
    created_at: datetime
