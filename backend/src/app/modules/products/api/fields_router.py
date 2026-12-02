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
from app.modules.products.api.schemas import ConfirmFieldRequest, ProductDetailResponse
from app.modules.products.service import confirm_field as confirm_field_service
from app.modules.products.service import get_product as get_product_service

fields_router = APIRouter(prefix="/fact-fields", tags=["products"])


@fields_router.post("/{field_id}/confirm", response_model=ProductDetailResponse)
async def confirm_field(
    field_id: UUID,
    payload: ConfirmFieldRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
    actor: CurrentUser = Depends(require_seller),
    _csrf: None = Depends(require_csrf),
    _origin: None = Depends(require_trusted_origin),
) -> ProductDetailResponse:
    field = await confirm_field_service.confirm_field(
        session,
        actor=actor,
        field_id=field_id,
        value_text=payload.value_text,
        value_numeric=payload.value_numeric,
        value_json=payload.value_json,
        unit=payload.unit,
        ip=request.client.host if request.client else None,
    )
    product, fields = await get_product_service.get_product_detail(
        session, actor=actor, product_id=field.product_id
    )
    return product_detail_response(product, fields)


@fields_router.post("/{field_id}/reject", response_model=ProductDetailResponse)
async def reject_field(
    field_id: UUID,
    request: Request,
    session: AsyncSession = Depends(get_session),
    actor: CurrentUser = Depends(require_seller),
    _csrf: None = Depends(require_csrf),
    _origin: None = Depends(require_trusted_origin),
) -> ProductDetailResponse:
    field = await confirm_field_service.reject_field(
        session,
        actor=actor,
        field_id=field_id,
        ip=request.client.host if request.client else None,
    )
    product, fields = await get_product_service.get_product_detail(
        session, actor=actor, product_id=field.product_id
    )
    return product_detail_response(product, fields)
