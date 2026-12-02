from __future__ import annotations

from app.modules.markets.domain.scoring_engine import score_countries
from app.modules.markets.domain.types import MarketData

WEIGHTS = {
    "volume": 0.3,
    "growth": 0.2,
    "unit_value": 0.15,
    "access": 0.15,
    "competition": 0.1,
    "logistics": 0.1,
    "buyer_density": 0.0,
}


def _data(code: str, base: float, growth: float, tariff: float, days: int) -> MarketData:
    return MarketData(
        country_code=code,
        import_values={2022: base, 2023: base * (1 + growth), 2024: base * (1 + growth) ** 2},
        quantity_latest=base,
        exporter_values={"ID": 40, "VN": 30, "MY": 20, "TH": 10},
        tariff_pct=tariff,
        barrier_penalty=0,
        transit_days=days,
        outreach_enabled=False,
    )


def test_scoring_is_deterministic_and_ranked():
    data = [
        _data("DE", 100, 0.05, 0, 30),
        _data("US", 200, 0.03, 0, 35),
        _data("AE", 50, 0.10, 5, 18),
        _data("JP", 120, -0.01, 0, 14),
    ]
    first = score_countries(data, weights=WEIGHTS, current_year=2026)
    second = score_countries(data, weights=WEIGHTS, current_year=2026)
    assert [row.score_total for row in first] == [row.score_total for row in second]
    assert all(row.factor_breakdown for row in first)
    assert first[0].rank == 1


def test_import_ban_is_excluded():
    data = [
        _data("DE", 100, 0.05, 0, 30),
        MarketData(country_code="IR", import_ban=True),
    ]
    result = score_countries(data, weights=WEIGHTS, current_year=2026)
    assert [row.country_code for row in result] == ["DE"]


def test_missing_factor_lowers_confidence():
    data = [
        _data("DE", 100, 0.05, 0, 30),
        MarketData(country_code="US", import_values={2024: 100}, quantity_latest=None),
    ]
    result = score_countries(data, weights=WEIGHTS, current_year=2026)
    us = next(row for row in result if row.country_code == "US")
    assert us.confidence == "low"
    assert "growth" in us.data_gaps
