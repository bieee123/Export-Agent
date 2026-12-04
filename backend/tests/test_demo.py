from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from uuid import UUID, uuid4

import pytest
from scripts.market_seed import seed_market
from sqlalchemy import func, select

from app.core.audit.audit_log import hash_ip
from app.core.db.session import SessionLocal
from app.core.errors.base import AppError
from app.core.http.safe_fetch import FetchedPage
from app.gateways.captcha.verify import verify_captcha
from app.gateways.llm.client import LlmResult
from app.modules.ai_ops.repo.models import LlmRun
from app.modules.demo.repo import demo_repo
from app.modules.demo.repo.models import DemoRequest
from app.modules.demo.service.cleanup_demo import cleanup_expired
from tests.auth_helpers import auth_headers


@pytest.fixture
def market_data(admin_session):
    with admin_session.begin():
        seed_market(admin_session)


def _page(url: str) -> FetchedPage:
    return FetchedPage(
        requested_url=url,
        final_url=url,
        status_code=200,
        content_type="text/html",
        text="Briket arang tempurung kelapa. MOQ 1000 kg.",
        content_hash="a" * 64,
        robots_allowed=True,
    )


async def _post(client, url: str, *, captcha: str = "dev", consent: bool = True):
    return await client.post(
        "/api/v1/public/demo-requests",
        json={"website_url": url, "captcha_token": captcha, "consent": consent},
    )


@pytest.mark.asyncio
async def test_demo_rejects_missing_consent_and_bad_captcha(client, baseline):
    response = await _post(client, "https://example.com", consent=False)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "DEM-003"

    response = await _post(client, "https://example.com", captcha="wrong")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "DEM-002"


@pytest.mark.asyncio
async def test_demo_pipeline_returns_three_countries(
    client, baseline, market_data, admin_session, monkeypatch
):
    async def fake_fetch(url: str) -> FetchedPage:
        return _page(url)

    monkeypatch.setattr(
        "app.modules.demo.service.run_demo_pipeline.fetch_page", fake_fetch
    )
    response = await _post(client, "https://example.com/briket")
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "completed"
    assert body["cached"] is False
    assert body["product_guess"]["hs_code"] == "4402.90"
    assert len(body["top_countries"]) == 3
    assert body["top_countries"][0]["country_code"]
    assert body["buyer_preview"] == []

    fetched = await client.get(f"/api/v1/public/demo-requests/{body['id']}")
    assert fetched.status_code == 200
    assert fetched.json()["top_countries"] == body["top_countries"]

    pilot = await client.post(
        f"/api/v1/public/demo-requests/{body['id']}/pilot",
        json={"email": "lead@example.com", "marketing_consent": True},
    )
    assert pilot.status_code == 200
    rejected = await client.post(
        f"/api/v1/public/demo-requests/{body['id']}/pilot",
        json={"email": "lead@example.com", "marketing_consent": False},
    )
    assert rejected.status_code == 400
    with admin_session.begin():
        assert admin_session.scalar(select(func.count()).select_from(LlmRun)) == 1
        row = admin_session.get(DemoRequest, UUID(body["id"]))
        assert row.contact_email == "lead@example.com"
        assert row.marketing_consent is True


@pytest.mark.asyncio
async def test_demo_cache_reuses_domain_result(
    client, baseline, market_data, admin_session, monkeypatch
):
    async def fake_fetch(url: str) -> FetchedPage:
        return _page(url)

    monkeypatch.setattr(
        "app.modules.demo.service.run_demo_pipeline.fetch_page", fake_fetch
    )
    first = await _post(client, "https://example.com/one")
    assert first.status_code == 201
    second = await _post(client, "https://example.com/two")
    assert second.status_code == 201
    assert second.json()["cached"] is True
    assert second.json()["top_countries"] == first.json()["top_countries"]
    with admin_session.begin():
        count = admin_session.scalar(select(func.count()).select_from(LlmRun))
        assert count == 1


@pytest.mark.asyncio
async def test_demo_unsupported_category_is_blocked(
    client, baseline, market_data, monkeypatch
):
    async def fake_fetch(url: str) -> FetchedPage:
        return _page(url)

    async def fake_llm(*args, **kwargs) -> LlmResult:
        return LlmResult(
            text='{"product_name":"Kopi","hs_code":"9999.99","confidence":0.9}',
            run_id=uuid4(),
            cost_usd=Decimal("0"),
        )

    monkeypatch.setattr(
        "app.modules.demo.service.run_demo_pipeline.fetch_page", fake_fetch
    )
    monkeypatch.setattr(
        "app.modules.demo.service.run_demo_pipeline.call_llm", fake_llm
    )
    response = await _post(client, "https://example.com/kopi")
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "blocked"
    assert "belum didukung" in body["error"]


def _failed_row(admin_session, *, domain: str, ip_hash: str) -> None:
    with admin_session.begin():
        admin_session.add(
            DemoRequest(
                website_url=f"https://{domain}/old",
                domain=domain,
                ip_hash=ip_hash,
                status="failed",
                buyer_preview=[],
                expires_at=datetime.now(UTC) + timedelta(days=30),
            )
        )


@pytest.mark.asyncio
async def test_demo_ip_limit_is_database_backed(client, baseline, admin_session):
    ip_hash = hash_ip("127.0.0.1")
    for index in range(3):
        _failed_row(admin_session, domain=f"old{index}.example", ip_hash=ip_hash)
    response = await _post(client, "https://example.com/new")
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "DEM-004"


@pytest.mark.asyncio
async def test_demo_domain_limit_is_database_backed(client, baseline, admin_session):
    _failed_row(admin_session, domain="example.com", ip_hash=hash_ip("10.0.0.1"))
    response = await _post(client, "https://example.com")
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "DEM-004"


@pytest.mark.asyncio
async def test_cached_demo_rows_do_not_count_toward_limits(admin_session):
    ip_hash = hash_ip("127.0.0.1")
    future = datetime.now(UTC) + timedelta(days=30)
    with admin_session.begin():
        for _ in range(3):
            admin_session.add(
                DemoRequest(
                    website_url="https://ashacoco.com",
                    domain="ashacoco.com",
                    ip_hash=ip_hash,
                    status="completed",
                    cached=True,
                    top_countries=[],
                    buyer_preview=[],
                    expires_at=future,
                )
            )
    since = datetime.now(UTC).replace(hour=0, minute=0, second=0, microsecond=0)
    async with SessionLocal() as session:
        assert await demo_repo.count_since(session, since=since, ip_hash=ip_hash) == 0
        assert await demo_repo.count_since(session, since=since, domain="ashacoco.com") == 0


@pytest.mark.asyncio
async def test_expired_demo_is_removed_on_next_request(
    client, baseline, market_data, admin_session, monkeypatch
):
    expired = DemoRequest(
        website_url="https://example.com/expired",
        domain="example.com",
        ip_hash=hash_ip("10.0.0.2"),
        status="completed",
        top_countries=[],
        buyer_preview=[],
        expires_at=datetime.now(UTC) - timedelta(days=1),
    )
    with admin_session.begin():
        admin_session.add(expired)
        admin_session.flush()
        expired_id = expired.id

    async def fake_fetch(url: str) -> FetchedPage:
        return _page(url)

    monkeypatch.setattr(
        "app.modules.demo.service.run_demo_pipeline.fetch_page", fake_fetch
    )
    response = await _post(client, "https://example.com/new")
    assert response.status_code == 201
    with admin_session.begin():
        assert admin_session.get(DemoRequest, expired_id) is None


@pytest.mark.asyncio
async def test_seller_claim_rejects_incomplete_demo(client, baseline, admin_session):
    row = DemoRequest(
        website_url="https://pending.example",
        domain="pending.example",
        ip_hash=hash_ip("10.0.0.10"),
        status="running",
        buyer_preview=[],
        expires_at=datetime.now(UTC) + timedelta(days=30),
    )
    with admin_session.begin():
        admin_session.add(row)
        admin_session.flush()
        demo_id = row.id
    response = await client.post(
        f"/api/v1/demo-requests/{demo_id}/claim",
        headers=auth_headers("owner@example.com"),
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "DEM-012"


@pytest.mark.asyncio
async def test_seller_claims_demo_and_lists_it(client, baseline, admin_session):
    row = DemoRequest(
        website_url="https://claim-test.example",
        domain="claim-test.example",
        ip_hash=hash_ip("10.0.0.9"),
        status="completed",
        product_guess={"name": "Kopi", "hs_code": "0901.11", "confidence": 0.9},
        top_countries=[{"country_code": "US", "score_total": 70}],
        country_scores=[{"country_code": "US", "score_total": 70}],
        buyer_preview=[],
        expires_at=datetime.now(UTC) + timedelta(days=30),
    )
    with admin_session.begin():
        admin_session.add(row)
        admin_session.flush()
        demo_id = row.id

    headers = auth_headers("owner@example.com")
    claimed = await client.post(
        f"/api/v1/demo-requests/{demo_id}/claim", headers=headers
    )
    assert claimed.status_code == 200, claimed.text
    assert claimed.json()["id"] == str(demo_id)
    assert claimed.json()["country_scores"][0]["country_code"] == "US"

    listed = await client.get("/api/v1/demo-requests", headers=headers)
    assert listed.status_code == 200
    assert any(item["id"] == str(demo_id) for item in listed.json())

    with admin_session.begin():
        stored = admin_session.get(DemoRequest, demo_id)
        assert stored.converted_organization_id == baseline["org_id"]


@pytest.mark.asyncio
async def test_cleanup_job_removes_expired_demo(admin_session):
    expired = DemoRequest(
        website_url="https://example.com/cleanup",
        domain="example.com",
        ip_hash=hash_ip("10.0.0.3"),
        status="completed",
        top_countries=[],
        buyer_preview=[],
        expires_at=datetime.now(UTC) - timedelta(days=1),
    )
    with admin_session.begin():
        admin_session.add(expired)
        admin_session.flush()
        expired_id = expired.id
    assert await cleanup_expired() == 1
    with admin_session.begin():
        assert admin_session.get(DemoRequest, expired_id) is None


@pytest.mark.asyncio
async def test_prod_rejects_dev_captcha(monkeypatch):
    monkeypatch.setattr(
        "app.gateways.captcha.verify.get_settings",
        lambda: SimpleNamespace(
            environment="prod", captcha_provider="dev", turnstile_secret=None
        ),
    )
    with pytest.raises(AppError) as exc:
        await verify_captcha("dev", None)
    assert exc.value.code == "DEM-001"
