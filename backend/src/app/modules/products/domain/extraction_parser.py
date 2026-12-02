from __future__ import annotations

import json
from typing import Any

from app.core.errors.base import AppError


def _parse_item(item: Any, allowed_keys: set[str]) -> dict[str, Any] | None:
    if not isinstance(item, dict):
        return None
    key = item.get("field_key")
    if key not in allowed_keys:
        return None
    confidence = item.get("confidence")
    try:
        confidence_value = max(0.0, min(1.0, float(confidence or 0)))
    except (TypeError, ValueError):
        confidence_value = 0.0
    has_value = any(
        item.get(name) not in (None, "")
        for name in ("value_text", "value_numeric", "value_json")
    )
    if has_value and not item.get("source_snippet"):
        raise AppError("PRO-006", "Nilai ekstraksi tanpa kutipan sumber.", status_code=400)
    return {
        "field_key": key,
        "value_text": item.get("value_text"),
        "value_numeric": item.get("value_numeric"),
        "value_json": item.get("value_json"),
        "unit": item.get("unit"),
        "source_snippet": item.get("source_snippet"),
        "confidence": confidence_value,
    }


def parse_extraction_output(raw: str, allowed_keys: set[str]) -> list[dict[str, Any]]:
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise AppError("PRO-006", "Keluaran ekstraksi bukan JSON.", status_code=400) from exc
    fields = payload.get("fields") if isinstance(payload, dict) else None
    if not isinstance(fields, list):
        raise AppError("PRO-006", "Keluaran ekstraksi tanpa fields.", status_code=400)
    parsed = (_parse_item(item, allowed_keys) for item in fields[:100])
    return [item for item in parsed if item is not None]
