from __future__ import annotations

from decimal import Decimal
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.markets.repo.models import (
    Country,
    CountryLogisticsProfile,
    CountryTradeBarrier,
    HsCode,
    MarketScore,
    MarketScoreRun,
    ScoringVersion,
    TradeStat,
)


async def get_hs_code(session: AsyncSession, code: str) -> HsCode | None:
    result = await session.execute(select(HsCode).where(HsCode.code == code))
    return result.scalar_one_or_none()


async def list_hs_codes(session: AsyncSession) -> list[HsCode]:
    result = await session.execute(select(HsCode).order_by(HsCode.code))
    return list(result.scalars().all())


async def list_countries(session: AsyncSession, codes: list[str] | None = None) -> list[Country]:
    statement = select(Country).order_by(Country.name)
    if codes:
        statement = statement.where(Country.iso2.in_(codes))
    result = await session.execute(statement)
    return list(result.scalars().all())


async def list_importer_countries(session: AsyncSession, hs_code_id: UUID) -> list[Country]:
    result = await session.execute(
        select(Country)
        .join(TradeStat, TradeStat.importer_country == Country.iso2)
        .where(TradeStat.hs_code_id == hs_code_id)
        .distinct()
        .order_by(Country.name)
    )
    return list(result.scalars().all())


async def trade_rows(
    session: AsyncSession, hs_code_id: UUID, country_codes: list[str]
) -> list[TradeStat]:
    result = await session.execute(
        select(TradeStat).where(
            TradeStat.hs_code_id == hs_code_id,
            TradeStat.importer_country.in_(country_codes),
        )
    )
    return list(result.scalars().all())


async def barriers(
    session: AsyncSession, hs_code_id: UUID, country_codes: list[str]
) -> list[CountryTradeBarrier]:
    result = await session.execute(
        select(CountryTradeBarrier).where(
            CountryTradeBarrier.country_code.in_(country_codes),
            (CountryTradeBarrier.hs_code_id == hs_code_id)
            | (CountryTradeBarrier.hs_code_id.is_(None)),
        )
    )
    return list(result.scalars().all())


async def logistics(
    session: AsyncSession, country_codes: list[str], origin: str = "ID"
) -> list[CountryLogisticsProfile]:
    result = await session.execute(
        select(CountryLogisticsProfile).where(
            CountryLogisticsProfile.origin_country == origin,
            CountryLogisticsProfile.destination_country.in_(country_codes),
        )
    )
    return list(result.scalars().all())


async def active_scoring_version(session: AsyncSession) -> ScoringVersion | None:
    result = await session.execute(
        select(ScoringVersion).where(ScoringVersion.is_active.is_(True)).limit(1)
    )
    return result.scalar_one_or_none()


async def create_run(
    session: AsyncSession,
    *,
    organization_id: UUID,
    product_id: UUID,
    hs_code_id: UUID,
    scoring_version_id: UUID,
    context: str,
    params: dict,
    created_by: UUID,
) -> MarketScoreRun:
    run = MarketScoreRun(
        organization_id=organization_id,
        product_id=product_id,
        hs_code_id=hs_code_id,
        scoring_version_id=scoring_version_id,
        context=context,
        params=params,
        status="running",
        created_by=created_by,
    )
    session.add(run)
    await session.flush()
    return run


async def add_scores(session: AsyncSession, run_id: UUID, rows: list[dict]) -> None:
    for row in rows:
        session.add(
            MarketScore(
                run_id=run_id,
                country_code=row["country_code"],
                score_total=Decimal(str(row["score_total"])),
                rank=row["rank"],
                confidence=row["confidence"],
                factor_breakdown=row["factor_breakdown"],
                data_gaps={"factors": row["data_gaps"]},
                explanation_text=row["explanation_text"],
                outreach_enabled=row["outreach_enabled"],
            )
        )
    await session.flush()


async def get_run(session: AsyncSession, run_id: UUID) -> MarketScoreRun | None:
    result = await session.execute(select(MarketScoreRun).where(MarketScoreRun.id == run_id))
    return result.scalar_one_or_none()


async def scores_for_run(session: AsyncSession, run_id: UUID) -> list[MarketScore]:
    result = await session.execute(
        select(MarketScore).where(MarketScore.run_id == run_id).order_by(MarketScore.rank)
    )
    return list(result.scalars().all())
