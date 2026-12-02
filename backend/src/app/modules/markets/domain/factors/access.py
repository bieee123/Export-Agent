from __future__ import annotations

from app.modules.markets.domain.types import MarketData


def compute_raw(data: MarketData) -> float | None:
    if data.import_ban or data.tariff_pct is None:
        return None
    value = 100 - 2 * data.tariff_pct - data.barrier_penalty
    return max(0.0, min(100.0, value))
