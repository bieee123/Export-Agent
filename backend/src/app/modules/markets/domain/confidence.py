from __future__ import annotations


def compute_confidence(
    *,
    available: int,
    total: int,
    latest_year: int | None,
    current_year: int,
) -> str:
    if available < 4:
        return "low"
    if latest_year is None:
        return "low"
    age = current_year - latest_year
    if available == total and age <= 2:
        return "high"
    if available >= total - 1 and age <= 3:
        return "medium"
    return "low"
