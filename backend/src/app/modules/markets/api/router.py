from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.session import get_session
from app.core.errors.base import NotFoundError
from app.core.security.csrf import require_csrf
from app.core.security.origin import require_trusted_origin
from app.modules.identity.api.deps import require_seller
from app.modules.identity.service.get_current_user import CurrentUser
from app.modules.markets.api.schemas import (
    CountryOption,
    HsCodeOption,
    MarketRunRequest,
    MarketRunResponse,
    MarketScoreResponse,
)
from app.modules.markets.service import market_data
from app.modules.markets.service.run_market_score import run_market_score

router = APIRouter(prefix="/market-score-runs", tags=["markets"])
data_router = APIRouter(prefix="/market-data", tags=["markets"])


def _response(run, scores) -> MarketRunResponse:
    return MarketRunResponse(
        id=run.id,
        product_id=run.product_id,
        status=run.status,
        context=run.context,
        created_at=run.created_at,
        scores=[MarketScoreResponse.model_validate(row) for row in scores],
    )


@router.post("", response_model=MarketRunResponse, status_code=201)
async def create_run(
    payload: MarketRunRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
    actor: CurrentUser = Depends(require_seller),
    _csrf: None = Depends(require_csrf),
    _origin: None = Depends(require_trusted_origin),
) -> MarketRunResponse:
    run, _ = await run_market_score(
        session,
        actor=actor,
        product_id=payload.product_id,
        hs_code=payload.hs_code,
        country_codes=payload.country_codes,
        ip=request.client.host if request.client else None,
    )
    scores = await market_data.scores_for_run(session, run.id)
    return _response(run, scores)


@router.get("/{run_id}", response_model=MarketRunResponse)
async def get_run(
    run_id: UUID,
    session: AsyncSession = Depends(get_session),
    _: CurrentUser = Depends(require_seller),
) -> MarketRunResponse:
    run = await market_data.get_run(session, run_id)
    if run is None:
        raise NotFoundError("MKT-005", "Market run tidak ditemukan.")
    scores = await market_data.scores_for_run(session, run_id)
    return _response(run, scores)


@data_router.get("/hs-codes", response_model=list[HsCodeOption])
async def list_hs_codes(
    session: AsyncSession = Depends(get_session),
    _: CurrentUser = Depends(require_seller),
) -> list[HsCodeOption]:
    rows = await market_data.list_hs_codes(session)
    return [HsCodeOption(code=row.code, description=row.description) for row in rows]


@data_router.get("/countries", response_model=list[CountryOption])
async def list_countries(
    session: AsyncSession = Depends(get_session),
    _: CurrentUser = Depends(require_seller),
) -> list[CountryOption]:
    rows = await market_data.list_countries(session)
    return [
        CountryOption(
            iso2=row.iso2, name=row.name, is_active_for_outreach=row.is_active_for_outreach
        )
        for row in rows
    ]
