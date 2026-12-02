from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit.audit_log import write_audit
from app.core.errors.base import AppError
from app.modules.identity.service.get_current_user import CurrentUser
from app.modules.products.domain.field_rules import validate_field_value
from app.modules.products.errors import FIELD_NOT_FOUND
from app.modules.products.repo import definition_repo, fact_field_repo, product_repo
from app.modules.products.service.get_product import get_product


async def _definition_for_field(session: AsyncSession, field):
    definitions = {item.field_key: item for item in await definition_repo.list_all(session)}
    definition = definitions.get(field.field_key)
    if definition is None:
        raise AppError(FIELD_NOT_FOUND, "Definisi field tidak ditemukan.", status_code=404)
    return definition


async def _audit_confirm(session: AsyncSession, actor: CurrentUser, field, ip: str | None):
    await write_audit(
        session,
        actor_user_id=actor.id,
        actor_type="user",
        organization_id=actor.organization_id,
        action="fact_field.confirm",
        entity_type="product_fact_field",
        entity_id=field.id,
        after={"field_key": field.field_key},
        ip=ip,
    )


async def confirm_field(
    session: AsyncSession,
    *,
    actor: CurrentUser,
    field_id: UUID,
    value_text: str | None,
    value_numeric,
    value_json,
    unit: str | None,
    ip: str | None,
):
    field = await fact_field_repo.get(session, field_id)
    if field is None:
        raise AppError(FIELD_NOT_FOUND, "Field tidak ditemukan.", status_code=404)
    product = await get_product(session, actor=actor, product_id=field.product_id)
    definition = await _definition_for_field(session, field)
    clean_text, clean_numeric, clean_json = validate_field_value(
        field_key=field.field_key,
        data_type=definition.data_type,
        value_text=value_text,
        value_numeric=value_numeric,
        value_json=value_json,
        validation_rule=definition.validation_rule,
    )
    await fact_field_repo.confirm(
        session,
        field,
        confirmed_by=actor.id,
        value_text=clean_text,
        value_numeric=clean_numeric,
        value_json=clean_json,
        unit=unit or definition.unit,
    )
    await product_repo.set_status(session, product, "pending_confirmation")
    await _audit_confirm(session, actor, field, ip)
    return field


async def reject_field(
    session: AsyncSession,
    *,
    actor: CurrentUser,
    field_id: UUID,
    ip: str | None,
):
    field = await fact_field_repo.get(session, field_id)
    if field is None:
        raise AppError(FIELD_NOT_FOUND, "Field tidak ditemukan.", status_code=404)
    await get_product(session, actor=actor, product_id=field.product_id)
    await fact_field_repo.reject(session, field)
    await write_audit(
        session,
        actor_user_id=actor.id,
        actor_type="user",
        organization_id=actor.organization_id,
        action="fact_field.reject",
        entity_type="product_fact_field",
        entity_id=field.id,
        ip=ip,
    )
    return field
