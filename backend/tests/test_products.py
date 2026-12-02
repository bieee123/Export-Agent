from __future__ import annotations

from decimal import Decimal
from uuid import uuid4

import pytest

from app.core.http.safe_fetch import FetchedPage
from app.gateways.llm.client import LlmResult
from app.modules.identity.repo.models import Organization
from app.modules.products.repo.models import Product


async def _login(client, email: str, password: str) -> str:
    response = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert response.status_code == 200, response.text
    return response.json()["csrf_token"]


async def _create_product(client, csrf: str, name: str = "Briket Kelapa") -> dict:
    response = await client.post(
        "/api/v1/products",
        json={"name": name},
        headers={"x-csrf-token": csrf},
    )
    assert response.status_code == 201, response.text
    return response.json()


async def _confirm(client, csrf: str, field: dict, **values) -> dict:
    response = await client.post(
        f"/api/v1/fact-fields/{field['id']}/confirm",
        json=values,
        headers={"x-csrf-token": csrf},
    )
    assert response.status_code == 200, response.text
    return response.json()


@pytest.mark.asyncio
async def test_product_fact_sheet_confirm_and_snapshot(client, baseline):
    csrf = await _login(client, "owner@example.com", "OwnerDevPassword123!")
    detail = await _create_product(client, csrf)
    fields = {row["field_key"]: row for row in detail["fields"]}
    values = {
        "product_name": {"value_text": "Briket Tempurung Kelapa"},
        "material": {"value_json": ["coconut_shell"]},
        "shape_size": {"value_text": "Kubus 25 mm"},
        "packaging": {"value_text": "Karung 25 kg"},
        "moq_kg": {"value_numeric": 1000},
        "origin_country": {"value_text": "Indonesia"},
    }
    for key, payload in values.items():
        detail = await _confirm(client, csrf, fields[key], **payload)
        fields = {row["field_key"]: row for row in detail["fields"]}

    snapshot = await client.post(
        f"/api/v1/products/{detail['product']['id']}/snapshots",
        headers={"x-csrf-token": csrf},
    )
    assert snapshot.status_code == 201, snapshot.text
    body = snapshot.json()
    assert body["version"] == 1
    assert len(body["snapshot_hash"]) == 64

    refreshed = await client.get(f"/api/v1/products/{detail['product']['id']}")
    assert refreshed.json()["product"]["status"] == "confirmed"


@pytest.mark.asyncio
async def test_product_snapshot_requires_required_fields(client, baseline):
    csrf = await _login(client, "owner@example.com", "OwnerDevPassword123!")
    detail = await _create_product(client, csrf)
    response = await client.post(
        f"/api/v1/products/{detail['product']['id']}/snapshots",
        headers={"x-csrf-token": csrf},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "PRO-007"


@pytest.mark.asyncio
async def test_extraction_uses_source_and_marks_pending(
    client, baseline, admin_session, monkeypatch
):
    csrf = await _login(client, "owner@example.com", "OwnerDevPassword123!")
    detail = await _create_product(client, csrf, name="Extract Test")
    product_id = detail["product"]["id"]
    with admin_session.begin():
        product = admin_session.get(Product, product_id)
        product.primary_website_url = "https://example.com"

    async def fake_fetch(url: str) -> FetchedPage:
        return FetchedPage(
            requested_url=url,
            final_url=url,
            status_code=200,
            content_type="text/html",
            text="MOQ 1000 kg ash 3%",
            content_hash="a" * 64,
            robots_allowed=True,
        )

    async def fake_llm(*args, **kwargs) -> LlmResult:
        return LlmResult(
            text=(
                '{"fields":[{"field_key":"moq_kg","value_numeric":1000,"unit":"kg",'
                '"source_snippet":"MOQ 1000 kg","confidence":0.9}]}'
            ),
            run_id=run_id,
            cost_usd=Decimal("0"),
        )

    from app.modules.ai_ops.repo.models import LlmRun

    run_id = uuid4()
    with admin_session.begin():
        admin_session.add(
            LlmRun(
                id=run_id,
                organization_id=baseline["org_id"],
                purpose="extract_fact_sheet",
                provider="test",
                model="test",
                status="success",
            )
        )

    monkeypatch.setattr(
        "app.modules.products.service.extract_fact_sheet.fetch_page", fake_fetch
    )
    monkeypatch.setattr(
        "app.modules.products.service.extract_fact_sheet.call_llm", fake_llm
    )
    response = await client.post(
        f"/api/v1/products/{product_id}/extract",
        headers={"x-csrf-token": csrf},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["product"]["status"] == "pending_confirmation"
    moq = next(row for row in body["fields"] if row["field_key"] == "moq_kg")
    assert moq["value_numeric"] == "1000.000000"
    assert moq["source_snippet"] == "MOQ 1000 kg"


@pytest.mark.asyncio
async def test_snapshot_is_append_only(client, baseline, admin_session):
    from sqlalchemy import update

    from app.modules.products.repo.models import FactSheetSnapshot

    csrf = await _login(client, "owner@example.com", "OwnerDevPassword123!")
    detail = await _create_product(client, csrf)
    fields = {row["field_key"]: row for row in detail["fields"]}
    values = {
        "product_name": {"value_text": "Briket Snapshot"},
        "material": {"value_json": ["coconut_shell"]},
        "shape_size": {"value_text": "Kubus"},
        "packaging": {"value_text": "Karung"},
        "moq_kg": {"value_numeric": 1000},
        "origin_country": {"value_text": "Indonesia"},
    }
    for key, payload in values.items():
        await _confirm(client, csrf, fields[key], **payload)
    snapshot = await client.post(
        f"/api/v1/products/{detail['product']['id']}/snapshots",
        headers={"x-csrf-token": csrf},
    )
    snapshot_id = snapshot.json()["id"]
    with pytest.raises(Exception) as exc:
        with admin_session.begin():
            admin_session.execute(
                update(FactSheetSnapshot)
                .where(FactSheetSnapshot.id == snapshot_id)
                .values(snapshot_hash="tampered")
            )
    assert "append-only" in str(exc.value).lower()


@pytest.mark.asyncio
async def test_product_rls_hides_other_tenant(client, baseline, admin_session):
    csrf = await _login(client, "owner@example.com", "OwnerDevPassword123!")
    with admin_session.begin():
        other = Organization(name="Other", country_code="ID", status="verified")
        admin_session.add(other)
        admin_session.flush()
        product = Product(organization_id=other.id, name="Other product", status="draft")
        admin_session.add(product)
        admin_session.flush()
        other_id = product.id
    response = await client.get(f"/api/v1/products/{other_id}")
    assert response.status_code == 404
    assert csrf
