from __future__ import annotations


def min_max(values: dict[str, float]) -> dict[str, float]:
    if not values:
        return {}
    low = min(values.values())
    high = max(values.values())
    if high == low:
        return {key: 0.5 for key in values}
    return {key: (value - low) / (high - low) for key, value in values.items()}


def inverted_min_max(values: dict[str, float]) -> dict[str, float]:
    return {key: 1 - value for key, value in min_max(values).items()}
