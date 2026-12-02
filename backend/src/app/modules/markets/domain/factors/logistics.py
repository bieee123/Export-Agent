from __future__ import annotations

from app.modules.markets.domain.types import MarketData


def compute_raw(data: MarketData) -> float | None:
    if data.transit_days is None:
        return None
    return float(data.transit_days)
