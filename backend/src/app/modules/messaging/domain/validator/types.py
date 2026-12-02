from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any


class Severity(StrEnum):
    FAIL = "fail"
    WARN = "warn"


@dataclass(frozen=True)
class Claim:
    text: str
    type: str
    field_key: str | None = None
    evidence_id: str | None = None


@dataclass(frozen=True)
class SnapshotField:
    field_key: str
    value_text: str | None
    value_numeric: float | None
    value_json: Any | None
    unit: str | None
    allow_in_messages: bool = True
    allow_in_first_touch: bool = True


@dataclass(frozen=True)
class MessageDraft:
    subject: str
    body: str
    claims: list[Claim]
    language: str = "en"


@dataclass(frozen=True)
class ValidationContext:
    draft: MessageDraft
    snapshot: dict[str, SnapshotField]
    purpose: str = "first_touch"
    target_language: str = "en"
    sender_name: str = ""
    sender_company: str = ""
    buyer_evidence_ids: frozenset[str] = frozenset()
    valid_document_keys: frozenset[str] = frozenset()
    attachments: list[dict[str, Any]] = field(default_factory=list)
    allowed_link_hosts: frozenset[str] = frozenset()
    test_mode: bool = False
    escalation_required: bool = False
    word_limit: int = 120


@dataclass(frozen=True)
class Issue:
    rule_id: str
    severity: Severity
    message: str
    excerpt: str = ""
    field_key: str | None = None


@dataclass(frozen=True)
class RuleResult:
    rule_id: str
    issues: list[Issue]


@dataclass(frozen=True)
class ValidationReport:
    status: str
    checks: list[dict[str, Any]]
    issues: list[Issue]
