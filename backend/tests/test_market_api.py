from __future__ import annotations

import pytest
from scripts.market_seed import seed_market

from tests.auth_helpers import auth_headers


@pytest.fixture
def market_data(admin_session):
    with admin_session.begin():
        seed_market(admin_session)


@pytest.mark.asyncio
async def test_market_score_run(client, baseline, market_data):
    headers = auth_headers("owner@example.com")
    product = await client.post(
        "/api/v1/products",
        json={"name": "Market Test"},
        headers=headers,
    )
    product_id = product.json()["product"]["id"]
    response = await client.post(
        "/api/v1/market-score-runs",
        json={"product_id": product_id, "hs_code": "4402.90"},
        headers=headers,
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["status"] == "completed"
    assert len(body["scores"]) == 10
    assert body["scores"][0]["rank"] == 1
    assert body["scores"][0]["score_total"] is not None
    assert body["scores"][0]["outreach_enabled"] is False

    fetched = await client.get(
        f"/api/v1/market-score-runs/{body['id']}", headers=headers
    )
    assert fetched.status_code == 200
    assert fetched.json()["scores"][0]["country_code"] == body["scores"][0]["country_code"]
