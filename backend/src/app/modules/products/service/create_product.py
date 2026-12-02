from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit.audit_log import write_audit
from app.core.http.ssrf_guard import assert_url_allowed
from app.modules.identity.service.get_current_user import CurrentUser
from app.modules.products.repo import definition_repo, fact_field_repo, product_repo


async def _seed_fields(session: AsyncSession, product_id) -> None:
    for definition in await definition_repo.list_all(session):
        await fact_field_repo.upsert(
            session,
            product_id=product_id,
            field_key=definition.field_key,
            value_text=None,
            value_numeric=None,
            value_json=None,
            unit=definition.unit,
            source_id=None,
            source_snippet=None,
            confidence=None,
            llm_run_id=None,
        )


async def create_product(
    session: AsyncSession,
    *,
    actor: CurrentUser,
    name: str,
    website_url: str | None,
    ip: str | None,
):
    clean_url = website_url.strip() if website_url else None
    if clean_url:
        assert_url_allowed(clean_url)
    product = await product_repo.create(
        session,
        organization_id=actor.organization_id,
        name=name.strip(),
        website_url=clean_url,
    )
    await _seed_fields(session, product.id)
    await write_audit(
        session,
        actor_user_id=actor.id,
        actor_type="user",
        organization_id=actor.organization_id,
        action="product.create",
        entity_type="product",
        entity_id=product.id,
        after={"name": product.name},
        ip=ip,
    )
    return product
