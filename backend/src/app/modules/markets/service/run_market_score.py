from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit.audit_log import write_audit
from app.core.errors.base import AppError, NotFoundError
from app.modules.identity.service.get_current_user import CurrentUser
from app.modules.markets.domain.scoring_engine import score_countries
from app.modules.markets.domain.types import MarketData
from app.modules.markets.repo import market_repo
from app.modules.products import public as products_public


def _import_values(rows) -> dict[int, float]:
    totals = [row for row in rows if row.exporter_country is None]
    values: dict[int, float] = {}
    for row in totals or rows:
        if row.value_usd is not None:
            values[row.year] = values.get(row.year, 0.0) + float(row.value_usd)
    return values


def _exporter_values(rows, latest_year: int | None) -> dict[str, float]:
    exporters: dict[str, float] = {}
    for row in rows:
        if row.exporter_country and row.year == latest_year and row.value_usd:
            exporters[row.exporter_country] = exporters.get(row.exporter_country, 0.0) + float(
                row.value_usd
            )
    return exporters


def _barrier_data(rows) -> tuple[float | None, float, bool]:
    tariff = None
    penalty = 0.0
    import_ban = False
    penalties = {"certification_required": 10, "quota": 20, "non_tariff": 10, "other": 10}
    for row in rows:
        if row.tariff_rate_pct is not None:
            tariff = max(tariff or 0.0, float(row.tariff_rate_pct))
        if row.barrier_type == "import_ban":
            import_ban = True
        penalty += penalties.get(row.barrier_type, 0.0)
    return tariff, penalty, import_ban


def _trade_data(rows) -> tuple[dict[int, float], float | None, dict[str, float]]:
    values = _import_values(rows)
    latest_year = max(values) if values else None
    totals = [row for row in rows if row.exporter_country is None]
    quantity = next(
        (float(row.quantity) for row in totals if row.year == latest_year and row.quantity),
        None,
    )
    return values, quantity, _exporter_values(rows, latest_year)


def _data_for_country(
    *,
    country,
    trade_rows,
    barrier_rows,
    logistics_rows,
) -> MarketData:
    values, quantity, exporters = _trade_data(trade_rows)
    tariff, penalty, import_ban = _barrier_data(barrier_rows)
    transit = next(
        (
            row.typical_transit_days
            for row in logistics_rows
            if row.destination_country == country.iso2
        ),
        None,
    )
    return MarketData(
        country_code=country.iso2,
        import_values=values,
        quantity_latest=quantity,
        exporter_values=exporters,
        tariff_pct=tariff,
        barrier_penalty=penalty,
        import_ban=import_ban,
        transit_days=transit,
        outreach_enabled=country.is_active_for_outreach,
    )


async def _load_inputs(session, actor, product_id, hs_code, country_codes):
    product = await products_public.get_product(session, product_id)
    if product is None or product.organization_id != actor.organization_id:
        raise AppError("MKT-001", "Produk tidak ditemukan.", status_code=404)
    hs = await market_repo.get_hs_code(session, hs_code)
    if hs is None:
        raise NotFoundError("MKT-002", "HS code tidak ditemukan.")
    version = await market_repo.active_scoring_version(session)
    if version is None:
        raise AppError("MKT-003", "Belum ada scoring version aktif.", status_code=400)
    if country_codes:
        countries = await market_repo.list_countries(session, country_codes)
    else:
        countries = await market_repo.list_importer_countries(session, hs.id)
    codes = [country.iso2 for country in countries]
    if not codes:
        raise AppError("MKT-004", "Tidak ada negara kandidat.", status_code=400)
    return product, hs, version, countries


def _score_rows(scores) -> list[dict]:
    return [
        {
            "country_code": item.country_code,
            "score_total": item.score_total,
            "rank": item.rank,
            "confidence": item.confidence,
            "factor_breakdown": item.factor_breakdown,
            "data_gaps": item.data_gaps,
            "explanation_text": item.explanation_text,
            "outreach_enabled": item.outreach_enabled,
        }
        for item in scores
    ]


async def _save_run(
    session,
    *,
    actor,
    product,
    hs,
    version,
    scores,
    codes,
    ip,
):
    run = await market_repo.create_run(
        session,
        organization_id=actor.organization_id,
        product_id=product.id,
        hs_code_id=hs.id,
        scoring_version_id=version.id,
        context="seller",
        params={"countries": codes, "hs_code": hs.code},
        created_by=actor.id,
    )
    await market_repo.add_scores(session, run.id, _score_rows(scores))
    run.status = "completed"
    run.completed_at = datetime.now(UTC)
    await session.flush()
    await write_audit(
        session,
        actor_user_id=actor.id,
        actor_type="user",
        organization_id=actor.organization_id,
        action="market.score",
        entity_type="market_score_run",
        entity_id=run.id,
        after={"countries": len(scores), "hs_code": hs.code},
        ip=ip,
    )
    return run


def build_data(countries, trades, barriers, logistics) -> list[MarketData]:
    return [
        _data_for_country(
            country=country,
            trade_rows=[row for row in trades if row.importer_country == country.iso2],
            barrier_rows=[row for row in barriers if row.country_code == country.iso2],
            logistics_rows=logistics,
        )
        for country in countries
    ]


async def run_market_score(
    session: AsyncSession,
    *,
    actor: CurrentUser,
    product_id: UUID,
    hs_code: str,
    country_codes: list[str] | None,
    ip: str | None,
):
    product, hs, version, countries = await _load_inputs(
        session, actor, product_id, hs_code, country_codes
    )
    codes = [country.iso2 for country in countries]
    trades = await market_repo.trade_rows(session, hs.id, codes)
    barriers = await market_repo.barriers(session, hs.id, codes)
    logistics = await market_repo.logistics(session, codes)
    data = build_data(countries, trades, barriers, logistics)
    scores = score_countries(
        data,
        weights=version.weights,
        current_year=datetime.now(UTC).year,
    )
    run = await _save_run(
        session,
        actor=actor,
        product=product,
        hs=hs,
        version=version,
        scores=scores,
        codes=codes,
        ip=ip,
    )
    return run, scores
