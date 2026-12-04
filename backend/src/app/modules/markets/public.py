from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.markets.domain.scoring_engine import score_countries
from app.modules.markets.repo import market_repo
from app.modules.markets.repo.models import HsCode
from app.modules.markets.service.run_market_score import build_data


async def list_hs_codes(session: AsyncSession) -> list[HsCode]:
    return await market_repo.list_hs_codes(session)


async def top_countries_for_hs(
    session: AsyncSession, hs_code: str, *, limit: int | None = 3
) -> tuple[HsCode, list[dict]] | None:
    hs = await market_repo.get_hs_code(session, hs_code)
    version = await market_repo.active_scoring_version(session)
    if hs is None or version is None:
        return None
    countries = await market_repo.list_importer_countries(session, hs.id)
    codes = [country.iso2 for country in countries]
    if not codes:
        return hs, []
    trades = await market_repo.trade_rows(session, hs.id, codes)
    barriers = await market_repo.barriers(session, hs.id, codes)
    logistics = await market_repo.logistics(session, codes)
    data = build_data(countries, trades, barriers, logistics)
    scores = score_countries(
        data, weights=version.weights, current_year=datetime.now(UTC).year
    )
    names = {country.iso2: country.name for country in countries}
    ranked = [item for item in scores if item.rank > 0]
    selected = ranked if limit is None else ranked[:limit]
    rows = [
        {
            "country_code": item.country_code,
            "country_name": names.get(item.country_code, item.country_code),
            "score_total": item.score_total,
            "confidence": item.confidence,
            "explanation_text": item.explanation_text,
            "outreach_enabled": item.outreach_enabled,
        }
        for item in selected
    ]
    return hs, rows
