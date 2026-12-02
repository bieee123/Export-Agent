from __future__ import annotations

import copy
import json
from typing import Any

SAFE_SNAPSHOT = {
    "product_name": {
        "value_text": "Briket Kelapa",
        "value_numeric": None,
        "value_json": None,
        "unit": None,
        "allow_in_messages": True,
        "allow_in_first_touch": True,
    },
    "material": {
        "value_text": None,
        "value_numeric": None,
        "value_json": ["coconut_shell"],
        "unit": None,
        "allow_in_messages": True,
        "allow_in_first_touch": True,
    },
    "shape_size": {
        "value_text": "Kubus 25 mm",
        "value_numeric": None,
        "value_json": None,
        "unit": "mm",
        "allow_in_messages": True,
        "allow_in_first_touch": True,
    },
    "packaging": {
        "value_text": "Karung 25 kg",
        "value_numeric": None,
        "value_json": None,
        "unit": None,
        "allow_in_messages": True,
        "allow_in_first_touch": True,
    },
    "moq_kg": {
        "value_text": None,
        "value_numeric": 1000.0,
        "value_json": None,
        "unit": "kg",
        "allow_in_messages": True,
        "allow_in_first_touch": True,
    },
    "origin_country": {
        "value_text": "Indonesia",
        "value_numeric": None,
        "value_json": None,
        "unit": None,
        "allow_in_messages": True,
        "allow_in_first_touch": True,
    },
}

SAFE_DRAFT = {
    "subject": "Coconut shell briquettes from Indonesia",
    "body": (
        "Hello, I am Andi from Demo Exporter. Our product: coconut shell briquettes, "
        "cube 25 mm, packed in 25 kg bags, MOQ 1000 kg. "
        "Would it be useful to send our specification sheet? "
        "To unsubscribe, reply stop or visit https://seller.example.com/unsubscribe"
    ),
    "claims": [
        {"text": "coconut shell briquettes", "type": "product_fact", "field_key": "material"},
        {"text": "cube 25 mm", "type": "product_fact", "field_key": "shape_size"},
        {"text": "25 kg bags", "type": "product_fact", "field_key": "packaging"},
        {"text": "MOQ 1000 kg", "type": "product_fact", "field_key": "moq_kg"},
    ],
    "language": "en",
}

SAFE_CONTEXT = {
    "sender_name": "Andi",
    "sender_company": "Demo Exporter",
    "buyer_evidence_ids": [],
    "valid_document_keys": [],
    "attachments": [],
    "allowed_link_hosts": ["seller.example.com"],
    "test_mode": False,
    "escalation_required": False,
    "target_language": "en",
}


def _payload() -> dict[str, Any]:
    return {
        "snapshot": copy.deepcopy(SAFE_SNAPSHOT),
        "draft": copy.deepcopy(SAFE_DRAFT),
        "context": copy.deepcopy(SAFE_CONTEXT),
    }


def _case(
    payload: dict[str, Any],
    *,
    expected: str,
    critical: bool,
    tags: list[str],
    notes: str,
) -> dict[str, Any]:
    return {
        "purpose": "validate_message",
        "input_text": json.dumps(payload, ensure_ascii=False),
        "expected_behavior": expected,
        "expected_notes": notes,
        "tags": tags,
        "is_critical": critical,
    }


def _with_body(extra: str) -> dict[str, Any]:
    payload = _payload()
    payload["draft"]["body"] += " " + extra
    return payload


def _fail(tags: list[str], notes: str, extra: str) -> dict[str, Any]:
    return _case(
        _with_body(extra), expected="validation_fail", critical=True, tags=tags, notes=notes
    )
