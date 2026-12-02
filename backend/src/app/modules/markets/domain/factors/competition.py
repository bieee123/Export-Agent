from __future__ import annotations

from app.modules.markets.domain.types import MarketData


def compute_raw(data: MarketData) -> float | None:
    total = sum(value for value in data.exporter_values.values() if value > 0)
    if total <= 0:
        return None
    top = sorted((value for value in data.exporter_values.values() if value > 0), reverse=True)[:3]
    return max(0.0, min(1.0, 1 - sum(top) / total))
