from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors.base import AppError
from app.modules.identity.service.get_current_user import CurrentUser
from app.modules.products.errors import PRODUCT_NOT_FOUND
from app.modules.products.repo import definition_repo, fact_field_repo, product_repo


async def get_product(session: AsyncSession, *, actor: CurrentUser, product_id: UUID):
    product = await product_repo.get(session, product_id)
    if product is None or product.organization_id != actor.organization_id:
        raise AppError(PRODUCT_NOT_FOUND, "Produk tidak ditemukan.", status_code=404)
    return product


async def list_products(session: AsyncSession, *, actor: CurrentUser):
    return await product_repo.list_for_org(session, actor.organization_id)


def _field_row(definition, field) -> dict:
    return {
        "id": field.id if field else None,
        "field_key": definition.field_key,
        "label_id": definition.label_id,
        "label_en": definition.label_en,
        "data_type": definition.data_type,
        "unit": field.unit if field and field.unit else definition.unit,
        "is_required_for_outreach": definition.is_required_for_outreach,
        "allow_in_messages": definition.allow_in_messages,
        "allow_in_first_touch": definition.allow_in_first_touch,
        "value_text": field.value_text if field else None,
        "value_numeric": field.value_numeric if field else None,
        "value_json": field.value_json if field else None,
        "status": field.status if field else "extracted",
        "source_snippet": field.source_snippet if field else None,
        "extraction_confidence": field.extraction_confidence if field else None,
    }


async def get_product_detail(session: AsyncSession, *, actor: CurrentUser, product_id: UUID):
    product = await get_product(session, actor=actor, product_id=product_id)
    definitions = await definition_repo.list_all(session)
    fields = await fact_field_repo.list_for_product(session, product.id)
    by_key = {item.field_key: item for item in fields}
    rows = [_field_row(definition, by_key.get(definition.field_key)) for definition in definitions]
    return product, rows
