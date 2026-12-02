from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class EvalRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    validator_version: str
    model: str
    total_cases: int
    passed: int
    failed: int
    critical_failed: int
    status: str
    completed_at: datetime | None


class EvalResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    test_case_id: UUID
    output_text: str | None
    verdict: str
    failure_type: str | None
    notes: str | None
