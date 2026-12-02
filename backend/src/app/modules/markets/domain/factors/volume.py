from __future__ import annotations

import math

from app.modules.markets.domain.types import MarketData


def compute_raw(data: MarketData) -> float | None:
    values = [value for value in data.import_values.values() if value is not None]
    if not values:
        return None
    average = sum(values) / len(values)
    return math.log10(average + 1)
