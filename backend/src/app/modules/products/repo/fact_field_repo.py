from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.products.repo.models import ProductFactField


async def list_for_product(
    session: AsyncSession, product_id: UUID
) -> list[ProductFactField]:
    result = await session.execute(
        select(ProductFactField)
        .where(ProductFactField.product_id == product_id)
        .order_by(ProductFactField.field_key)
    )
    return list(result.scalars().all())


async def get(session: AsyncSession, field_id: UUID) -> ProductFactField | None:
    result = await session.execute(
        select(ProductFactField).where(ProductFactField.id == field_id)
    )
    return result.scalar_one_or_none()


def _apply_values(
    field: ProductFactField,
    *,
    value_text: str | None,
    value_numeric: Decimal | None,
    value_json: Any | None,
    unit: str | None,
    source_id: UUID | None,
    source_snippet: str | None,
    confidence: float | None,
    llm_run_id: UUID | None,
) -> None:
    field.value_text = value_text
    field.value_numeric = value_numeric
    field.value_json = value_json
    field.unit = unit
    field.source_id = source_id
    field.source_snippet = source_snippet
    field.extraction_confidence = (
        Decimal(str(confidence)) if confidence is not None else None
    )
    field.llm_run_id = llm_run_id


async def upsert(
    session: AsyncSession,
    *,
    product_id: UUID,
    field_key: str,
    value_text: str | None,
    value_numeric: Decimal | None,
    value_json: Any | None,
    unit: str | None,
    source_id: UUID | None,
    source_snippet: str | None,
    confidence: float | None,
    llm_run_id: UUID | None,
) -> ProductFactField:
    existing = (
        await session.execute(
            select(ProductFactField).where(
                ProductFactField.product_id == product_id,
                ProductFactField.field_key == field_key,
            )
        )
    ).scalar_one_or_none()
    if existing is None:
        existing = ProductFactField(
            product_id=product_id, field_key=field_key, status="extracted"
        )
        session.add(existing)
    _apply_values(
        existing,
        value_text=value_text,
        value_numeric=value_numeric,
        value_json=value_json,
        unit=unit,
        source_id=source_id,
        source_snippet=source_snippet,
        confidence=confidence,
        llm_run_id=llm_run_id,
    )
    await session.flush()
    return existing


async def confirm(
    session: AsyncSession,
    field: ProductFactField,
    *,
    confirmed_by: UUID,
    value_text: str | None,
    value_numeric: Decimal | None,
    value_json: Any | None,
    unit: str | None,
) -> ProductFactField:
    field.value_text = value_text
    field.value_numeric = value_numeric
    field.value_json = value_json
    field.unit = unit
    field.status = "confirmed"
    field.confirmed_by = confirmed_by
    field.confirmed_at = datetime.now(UTC)
    await session.flush()
    return field


async def reject(session: AsyncSession, field: ProductFactField) -> ProductFactField:
    field.status = "rejected"
    field.confirmed_by = None
    field.confirmed_at = None
    await session.flush()
    return field
