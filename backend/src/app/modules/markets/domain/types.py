from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class MarketData:
    country_code: str
    import_values: dict[int, float] = field(default_factory=dict)
    quantity_latest: float | None = None
    exporter_values: dict[str, float] = field(default_factory=dict)
    tariff_pct: float | None = None
    barrier_penalty: float = 0.0
    import_ban: bool = False
    transit_days: int | None = None
    outreach_enabled: bool = False


@dataclass
class CountryScore:
    country_code: str
    score_total: float
    rank: int
    confidence: str
    factor_breakdown: dict
    data_gaps: list[str]
    explanation_text: str
    outreach_enabled: bool
