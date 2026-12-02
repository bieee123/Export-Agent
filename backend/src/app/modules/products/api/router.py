from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db.session import get_session
from app.core.security.csrf import require_csrf
from app.core.security.origin import require_trusted_origin
from app.modules.identity.api.deps import require_seller
from app.modules.identity.service.get_current_user import CurrentUser
from app.modules.products.api.presenters import product_detail_response
from app.modules.products.api.schemas import (
    CreateProductRequest,
    ProductDetailResponse,
    ProductSummary,
    SnapshotResponse,
)
from app.modules.products.service import create_product as create_product_service
from app.modules.products.service import create_snapshot as create_snapshot_service
from app.modules.products.service import extract_fact_sheet
from app.modules.products.service import get_product as get_product_service

router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=list[ProductSummary])
async def list_products(
    session: AsyncSession = Depends(get_session),
    actor: CurrentUser = Depends(require_seller),
) -> list[ProductSummary]:
    rows = await get_product_service.list_products(session, actor=actor)
    return [ProductSummary.model_validate(row) for row in rows]


@router.post("", response_model=ProductDetailResponse, status_code=201)
async def create_product(
    payload: CreateProductRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
    actor: CurrentUser = Depends(require_seller),
    _csrf: None = Depends(require_csrf),
    _origin: None = Depends(require_trusted_origin),
) -> ProductDetailResponse:
    product = await create_product_service.create_product(
        session,
        actor=actor,
        name=payload.name,
        website_url=payload.website_url,
        ip=request.client.host if request.client else None,
    )
    _, fields = await get_product_service.get_product_detail(
        session, actor=actor, product_id=product.id
    )
    return product_detail_response(product, fields)


@router.get("/{product_id}", response_model=ProductDetailResponse)
async def get_product(
    product_id: UUID,
    session: AsyncSession = Depends(get_session),
    actor: CurrentUser = Depends(require_seller),
) -> ProductDetailResponse:
    product, fields = await get_product_service.get_product_detail(
        session, actor=actor, product_id=product_id
    )
    return product_detail_response(product, fields)


@router.post("/{product_id}/extract", response_model=ProductDetailResponse)
async def extract_product(
    product_id: UUID,
    request: Request,
    session: AsyncSession = Depends(get_session),
    actor: CurrentUser = Depends(require_seller),
    _csrf: None = Depends(require_csrf),
    _origin: None = Depends(require_trusted_origin),
) -> ProductDetailResponse:
    product = await extract_fact_sheet.extract_fact_sheet(
        session,
        actor=actor,
        product_id=product_id,
        ip=request.client.host if request.client else None,
    )
    _, fields = await get_product_service.get_product_detail(
        session, actor=actor, product_id=product.id
    )
    return product_detail_response(product, fields)


@router.post("/{product_id}/snapshots", response_model=SnapshotResponse, status_code=201)
async def create_snapshot(
    product_id: UUID,
    request: Request,
    session: AsyncSession = Depends(get_session),
    actor: CurrentUser = Depends(require_seller),
    _csrf: None = Depends(require_csrf),
    _origin: None = Depends(require_trusted_origin),
) -> SnapshotResponse:
    snapshot = await create_snapshot_service.create_snapshot(
        session,
        actor=actor,
        product_id=product_id,
        ip=request.client.host if request.client else None,
    )
    return SnapshotResponse.model_validate(snapshot)
