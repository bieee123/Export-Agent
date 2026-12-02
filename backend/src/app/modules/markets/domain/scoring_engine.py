from __future__ import annotations

from app.modules.markets.domain.confidence import compute_confidence
from app.modules.markets.domain.factors import (
    access,
    competition,
    growth,
    logistics,
    unit_value,
    volume,
)
from app.modules.markets.domain.normalizer import inverted_min_max, min_max
from app.modules.markets.domain.types import CountryScore, MarketData

FACTORS = {
    "volume": volume.compute_raw,
    "growth": growth.compute_raw,
    "unit_value": unit_value.compute_raw,
    "access": access.compute_raw,
    "competition": competition.compute_raw,
    "logistics": logistics.compute_raw,
}
INVERTED = {"logistics"}


def _normalized(name: str, raws: dict[str, float]) -> dict[str, float]:
    if not raws:
        return {}
    if name == "access":
        return {key: max(0.0, min(1.0, value / 100)) for key, value in raws.items()}
    if name == "competition":
        return {key: max(0.0, min(1.0, value)) for key, value in raws.items()}
    if name in INVERTED:
        return inverted_min_max(raws)
    return min_max(raws)


def _factor_rows(data, raws, normalized, weights):
    breakdown = {}
    gaps = []
    used_weight = 0.0
    weighted = 0.0
    available = 0
    for name, weight in weights.items():
        if weight <= 0:
            continue
        raw = raws.get(name)
        norm = normalized.get(name, {}).get(data.country_code)
        if raw is None or norm is None:
            gaps.append(name)
            breakdown[name] = {"raw": raw, "normalized": None, "weight": weight, "contribution": 0}
            continue
        available += 1
        used_weight += weight
        weighted += weight * norm
        breakdown[name] = {
            "raw": raw,
            "normalized": norm,
            "weight": weight,
            "contribution": weight * norm,
        }
    return breakdown, gaps, used_weight, weighted, available


def _score_row(
    data: MarketData,
    *,
    raws: dict[str, float | None],
    normalized: dict[str, dict[str, float]],
    weights: dict[str, float],
    current_year: int,
) -> CountryScore:
    breakdown, gaps, used_weight, weighted, available = _factor_rows(
        data, raws, normalized, weights
    )
    score = 100 * weighted / used_weight if used_weight else 0.0
    latest_year = max(data.import_values) if data.import_values else None
    confidence = compute_confidence(
        available=available,
        total=len([w for w in weights.values() if w > 0]),
        latest_year=latest_year,
        current_year=current_year,
    )
    explanation = (
        f"{data.country_code}: skor {score:.1f}/100; faktor tersedia {available}; "
        f"data gap: {', '.join(gaps) if gaps else 'tidak ada'}."
    )
    return CountryScore(
        country_code=data.country_code,
        score_total=round(score, 2),
        rank=0,
        confidence=confidence,
        factor_breakdown=breakdown,
        data_gaps=gaps,
        explanation_text=explanation,
        outreach_enabled=data.outreach_enabled,
    )


def score_countries(
    data: list[MarketData],
    *,
    weights: dict[str, float],
    current_year: int,
) -> list[CountryScore]:
    candidates = [item for item in data if not item.import_ban]
    raws: dict[str, dict[str, float]] = {}
    all_raws: dict[str, dict[str, float | None]] = {}
    for name, compute in FACTORS.items():
        values = {item.country_code: compute(item) for item in candidates}
        all_raws[name] = values
        raws[name] = {key: value for key, value in values.items() if value is not None}
    normalized = {name: _normalized(name, values) for name, values in raws.items()}
    scores = [
        _score_row(
            item,
            raws=all_raws,
            normalized=normalized,
            weights=weights,
            current_year=current_year,
        )
        for item in candidates
    ]
    eligible = sorted(
        [item for item in scores if len(item.data_gaps) <= 2],
        key=lambda item: item.score_total,
        reverse=True,
    )
    for index, item in enumerate(eligible, start=1):
        item.rank = index
    return sorted(scores, key=lambda item: (item.rank == 0, -item.score_total))
