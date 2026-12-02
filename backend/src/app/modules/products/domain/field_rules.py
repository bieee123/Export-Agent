from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Any

from app.core.errors.base import AppError


def _validate_numeric(
    field_key: str,
    value_text: str | None,
    value_numeric: Decimal | None,
    rule: dict[str, Any],
) -> tuple[None, Decimal, None]:
    if value_numeric is None:
        if not value_text:
            raise AppError("PRO-005", f"Nilai {field_key} wajib diisi.", status_code=400)
        try:
            value_numeric = Decimal(value_text.strip())
        except InvalidOperation as exc:
            raise AppError(
                "PRO-005", f"Nilai {field_key} harus angka.", status_code=400
            ) from exc
    if "min" in rule and value_numeric < Decimal(str(rule["min"])):
        raise AppError("PRO-005", f"Nilai {field_key} di bawah minimum.", status_code=400)
    if "max" in rule and value_numeric > Decimal(str(rule["max"])):
        raise AppError("PRO-005", f"Nilai {field_key} di atas maksimum.", status_code=400)
    return None, value_numeric, None


def _validate_choice(
    field_key: str,
    value_text: str | None,
    value_json: Any | None,
    rule: dict[str, Any],
) -> tuple[str | None, None, list]:
    if isinstance(value_json, list):
        values = value_json
    elif value_text:
        values = [value_text.strip()]
    else:
        values = []
    if not values:
        raise AppError("PRO-005", f"Nilai {field_key} wajib diisi.", status_code=400)
    allowed = rule.get("values")
    if allowed and any(item not in allowed for item in values):
        raise AppError("PRO-005", f"Nilai {field_key} tidak diizinkan.", status_code=400)
    return value_text or None, None, values


def validate_field_value(
    *,
    field_key: str,
    data_type: str,
    value_text: str | None,
    value_numeric: Decimal | None,
    value_json: Any | None,
    validation_rule: dict[str, Any] | None,
) -> tuple[str | None, Decimal | None, Any | None]:
    rule = validation_rule or {}
    if data_type == "number":
        return _validate_numeric(field_key, value_text, value_numeric, rule)
    if data_type in {"enum", "list"}:
        return _validate_choice(field_key, value_text, value_json, rule)
    if not value_text or not value_text.strip():
        raise AppError("PRO-005", f"Nilai {field_key} wajib diisi.", status_code=400)
    return value_text.strip(), None, None
