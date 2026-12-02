from __future__ import annotations

from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit.audit_log import write_audit
from app.core.errors.base import AppError
from app.modules.identity.service.get_current_user import CurrentUser
from app.modules.products.domain.snapshot_builder import build_snapshot
from app.modules.products.errors import SNAPSHOT_REQUIRED_FIELDS
from app.modules.products.repo import definition_repo, fact_field_repo, product_repo, snapshot_repo
from app.modules.products.service.get_product import get_product


def _missing_required(definitions, by_key) -> tuple[list[str], list[str]]:
    required = [item for item in definitions if item.is_required_for_outreach]
    missing = [item.field_key for item in required if by_key.get(item.field_key) is None]
    unconfirmed = [
        item.field_key
        for item in required
        if by_key.get(item.field_key) is not None
        and by_key[item.field_key].status != "confirmed"
    ]
    return missing, unconfirmed


def _confirmed_rows(definitions, by_key) -> list[dict]:
    confirmed = []
    for definition in definitions:
        field = by_key.get(definition.field_key)
        if field is None or field.status != "confirmed":
            continue
        confirmed.append(
            {
                "field_key": definition.field_key,
                "value_text": field.value_text,
                "value_numeric": (
                    str(field.value_numeric) if field.value_numeric is not None else None
                ),
                "value_json": field.value_json,
                "unit": field.unit or definition.unit,
            }
        )
    return confirmed


def _assert_required(definitions, by_key) -> None:
    missing, unconfirmed = _missing_required(definitions, by_key)
    if missing or unconfirmed:
        raise AppError(
            SNAPSHOT_REQUIRED_FIELDS,
            "Field wajib belum dikonfirmasi.",
            status_code=400,
            details={"missing": missing, "unconfirmed": unconfirmed},
        )


async def create_snapshot(
    session: AsyncSession,
    *,
    actor: CurrentUser,
    product_id: UUID,
    ip: str | None,
):
    product = await get_product(session, actor=actor, product_id=product_id)
    definitions = await definition_repo.list_all(session)
    fields = await fact_field_repo.list_for_product(session, product.id)
    by_key = {item.field_key: item for item in fields}
    _assert_required(definitions, by_key)
    snapshot_json, snapshot_hash = build_snapshot(_confirmed_rows(definitions, by_key))
    version = await snapshot_repo.next_version(session, product.id)
    snapshot = await snapshot_repo.create(
        session,
        product_id=product.id,
        version=version,
        snapshot_json=snapshot_json,
        snapshot_hash=snapshot_hash,
        created_by=actor.id,
    )
    await product_repo.set_snapshot(session, product, snapshot.id)
    await write_audit(
        session,
        actor_user_id=actor.id,
        actor_type="user",
        organization_id=actor.organization_id,
        action="snapshot.create",
        entity_type="fact_sheet_snapshot",
        entity_id=snapshot.id,
        after={"version": version, "hash": snapshot_hash},
        ip=ip,
    )
    return snapshot
