from __future__ import annotations

from typing import Any

from app.modules.messaging.domain.validator.types import (
    Claim,
    MessageDraft,
    SnapshotField,
    ValidationContext,
)


def _snapshot(payload: dict[str, Any]) -> dict[str, SnapshotField]:
    fields = {}
    for key, value in (payload.get("snapshot") or {}).items():
        fields[key] = SnapshotField(
            field_key=key,
            value_text=value.get("value_text"),
            value_numeric=value.get("value_numeric"),
            value_json=value.get("value_json"),
            unit=value.get("unit"),
            allow_in_messages=bool(value.get("allow_in_messages", True)),
            allow_in_first_touch=bool(value.get("allow_in_first_touch", True)),
        )
    return fields


def _draft(payload: dict[str, Any]) -> MessageDraft:
    draft = payload.get("draft") or {}
    claims = [
        Claim(
            text=str(item.get("text", "")),
            type=str(item.get("type", "")),
            field_key=item.get("field_key"),
            evidence_id=item.get("evidence_id"),
        )
        for item in draft.get("claims", [])
    ]
    return MessageDraft(
        subject=str(draft.get("subject", "")),
        body=str(draft.get("body", "")),
        claims=claims,
        language=str(draft.get("language", "en")),
    )


def context_from_payload(payload: dict[str, Any]) -> ValidationContext:
    context = payload.get("context") or {}
    return ValidationContext(
        draft=_draft(payload),
        snapshot=_snapshot(payload),
        purpose=str(context.get("purpose", "first_touch")),
        target_language=str(context.get("target_language", "en")),
        sender_name=str(context.get("sender_name", "")),
        sender_company=str(context.get("sender_company", "")),
        buyer_evidence_ids=frozenset(context.get("buyer_evidence_ids", [])),
        valid_document_keys=frozenset(context.get("valid_document_keys", [])),
        attachments=list(context.get("attachments", [])),
        allowed_link_hosts=frozenset(context.get("allowed_link_hosts", [])),
        test_mode=bool(context.get("test_mode", False)),
        escalation_required=bool(context.get("escalation_required", False)),
    )
