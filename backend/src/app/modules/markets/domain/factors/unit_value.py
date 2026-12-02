from __future__ import annotations

from app.modules.markets.domain.types import MarketData


def compute_raw(data: MarketData) -> float | None:
    years = sorted(data.import_values)
    if not years or data.quantity_latest is None or data.quantity_latest <= 0:
        return None
    latest_value = data.import_values[years[-1]]
    if latest_value is None:
        return None
    return latest_value / data.quantity_latest
