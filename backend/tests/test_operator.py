from __future__ import annotations

import pytest

from tests.auth_helpers import auth_headers


@pytest.mark.asyncio
async def test_operator_requires_admin(client, baseline):
    response = await client.get(
        "/api/v1/operator/sellers", headers=auth_headers("owner@example.com")
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "IDN-003"


@pytest.mark.asyncio
async def test_operator_lists_sellers_and_updates_verification(client, baseline):
    headers = auth_headers("admin@example.com")
    sellers = await client.get("/api/v1/operator/sellers", headers=headers)
    assert sellers.status_code == 200
    rows = sellers.json()
    assert len(rows) == 1
    check_id = rows[0]["verifications"][0]["id"]

    update = await client.patch(
        f"/api/v1/operator/verification-checks/{check_id}",
        json={"status": "passed", "notes": "checked in test"},
        headers=headers,
    )
    assert update.status_code == 200
    assert update.json()["status"] == "passed"

    audit = await client.get("/api/v1/operator/audit-logs", headers=headers)
    assert audit.status_code == 200
    actions = [row["action"] for row in audit.json()]
    assert "seller_verification.update" in actions


@pytest.mark.asyncio
async def test_operator_mutation_requires_auth(client, baseline):
    sellers = await client.get(
        "/api/v1/operator/sellers", headers=auth_headers("admin@example.com")
    )
    check_id = sellers.json()[0]["verifications"][0]["id"]
    response = await client.patch(
        f"/api/v1/operator/verification-checks/{check_id}",
        json={"status": "passed"},
    )
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_operator_budget_kill_switch(client, baseline):
    headers = auth_headers("admin@example.com")
    budgets = await client.get("/api/v1/operator/budgets", headers=headers)
    assert budgets.status_code == 200
    budget = budgets.json()[0]
    assert budget["is_killed"] is False

    killed = await client.post(
        f"/api/v1/operator/budgets/{budget['id']}/kill",
        json={"is_killed": True},
        headers=headers,
    )
    assert killed.status_code == 200
    assert killed.json()["is_killed"] is True

    audit = await client.get("/api/v1/operator/audit-logs", headers=headers)
    assert "budget.kill" in [row["action"] for row in audit.json()]
