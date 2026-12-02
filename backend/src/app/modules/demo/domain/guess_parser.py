from __future__ import annotations

import json

from app.core.errors.base import AppError


def _confidence(value) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return 0.0
    return round(max(0.0, min(1.0, number)), 2)


def parse_guess(text: str, allowed_codes: set[str]) -> dict:
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise AppError("DEM-006", "Tebakan produk tidak valid.", status_code=400) from exc
    if not isinstance(data, dict):
        raise AppError("DEM-006", "Tebakan produk tidak valid.", status_code=400)
    code = str(data.get("hs_code", "")).strip()
    if code not in allowed_codes:
        raise AppError(
            "DEM-005",
            "Kategori produk belum didukung. Daftar tunggu tersedia.",
            status_code=400,
        )
    return {
        "name": str(data.get("product_name", "")).strip()[:200],
        "hs_code": code,
        "confidence": _confidence(data.get("confidence")),
        "label": "perkiraan",
    }
