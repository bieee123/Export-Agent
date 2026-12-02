from __future__ import annotations

import json
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit.audit_log import write_audit
from app.core.errors.base import AppError
from app.core.http.safe_fetch import fetch_page
from app.gateways.llm.client import call_llm
from app.modules.identity.service.get_current_user import CurrentUser
from app.modules.products.domain.extraction_parser import parse_extraction_output
from app.modules.products.errors import (
    EXTRACTION_INVALID,
    PRODUCT_NOT_FOUND,
    PRODUCT_URL_REQUIRED,
    ROBOTS_DISALLOWED,
)
from app.modules.products.repo import (
    definition_repo,
    fact_field_repo,
    product_repo,
    source_repo,
)

MAX_PAGE_CHARS = 12_000


def _prompt(definitions: list, page_text: str) -> str:
    schema = [
        {
            "field_key": item.field_key,
            "data_type": item.data_type,
            "unit": item.unit,
            "validation_rule": item.validation_rule,
        }
        for item in definitions
    ]
    return (
        "TASK: extract_fact_sheet\n"
        "Return ONLY JSON: {\"fields\":[{\"field_key\",\"value_text\",\"value_numeric\","
        "\"value_json\",\"unit\",\"source_snippet\",\"confidence\"}]}.\n"
        "Use null when absent. Every non-null value needs an exact source_snippet.\n"
        f"ALLOWED_FIELDS: {json.dumps(schema)}\n"
        f"PAGE_TEXT_START\n{page_text[:MAX_PAGE_CHARS]}\nPAGE_TEXT_END\n"
    )


async def _fetch_source(session: AsyncSession, product):
    try:
        page = await fetch_page(product.primary_website_url)
    except Exception:
        await product_repo.set_status(session, product, "draft")
        raise
    source = await source_repo.add(
        session,
        product_id=product.id,
        source_type="website_page",
        url=page.final_url,
        content_text=page.text,
        content_hash=page.content_hash,
        http_status=page.status_code,
        robots_allowed=page.robots_allowed,
    )
    if not page.robots_allowed:
        await product_repo.set_status(session, product, "draft")
        raise AppError(ROBOTS_DISALLOWED, "robots.txt melarang halaman ini.", status_code=400)
    return page, source


async def _apply_fields(
    session: AsyncSession,
    *,
    product_id: UUID,
    definitions: list,
    extracted: list[dict],
    source_id: UUID,
    run_id: UUID,
) -> None:
    by_key = {item["field_key"]: item for item in extracted}
    for definition in definitions:
        item = by_key.get(definition.field_key)
        await fact_field_repo.upsert(
            session,
            product_id=product_id,
            field_key=definition.field_key,
            value_text=item.get("value_text") if item else None,
            value_numeric=item.get("value_numeric") if item else None,
            value_json=item.get("value_json") if item else None,
            unit=item.get("unit") if item else definition.unit,
            source_id=source_id,
            source_snippet=item.get("source_snippet") if item else None,
            confidence=item.get("confidence") if item else None,
            llm_run_id=run_id,
        )


async def _load_product(session: AsyncSession, actor: CurrentUser, product_id: UUID):
    product = await product_repo.get(session, product_id)
    if product is None or product.organization_id != actor.organization_id:
        raise AppError(PRODUCT_NOT_FOUND, "Produk tidak ditemukan.", status_code=404)
    if not product.primary_website_url:
        raise AppError(PRODUCT_URL_REQUIRED, "URL website belum diisi.", status_code=400)
    return product


async def _extract(
    session: AsyncSession, actor: CurrentUser, product, page_text: str
) -> tuple[list, list[dict], object]:
    definitions = await definition_repo.list_all(session)
    try:
        result = await call_llm(
            session,
            purpose="extract_fact_sheet",
            prompt=_prompt(definitions, page_text),
            organization_id=actor.organization_id,
            entity_type="product",
            entity_id=product.id,
        )
    except Exception:
        await product_repo.set_status(session, product, "draft")
        raise
    try:
        extracted = parse_extraction_output(
            result.text, {d.field_key for d in definitions}
        )
    except AppError as exc:
        await product_repo.set_status(session, product, "draft")
        raise AppError(EXTRACTION_INVALID, str(exc), status_code=400) from exc
    return definitions, extracted, result


async def extract_fact_sheet(
    session: AsyncSession,
    *,
    actor: CurrentUser,
    product_id: UUID,
    ip: str | None,
):
    product = await _load_product(session, actor, product_id)
    await product_repo.set_status(session, product, "extracting")
    page, source = await _fetch_source(session, product)
    definitions, extracted, result = await _extract(session, actor, product, page.text)
    await _apply_fields(
        session,
        product_id=product.id,
        definitions=definitions,
        extracted=extracted,
        source_id=source.id,
        run_id=result.run_id,
    )
    await product_repo.set_status(session, product, "pending_confirmation")
    await write_audit(
        session,
        actor_user_id=actor.id,
        actor_type="user",
        organization_id=actor.organization_id,
        action="product.extract",
        entity_type="product",
        entity_id=product.id,
        after={"source_id": str(source.id), "fields": len(extracted)},
        ip=ip,
    )
    return product
