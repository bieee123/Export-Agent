from __future__ import annotations

from app.modules.markets.domain.types import MarketData


def compute_raw(data: MarketData) -> float | None:
    years = sorted(data.import_values)
    if len(years) < 2:
        return None
    first = data.import_values[years[0]]
    last = data.import_values[years[-1]]
    if first is None or last is None or first <= 0:
        return None
    periods = years[-1] - years[0]
    if periods <= 0:
        return None
    return (last / first) ** (1 / periods) - 1
