from __future__ import annotations

import pytest


async def _login(client, email: str, password: str) -> str:
    response = await client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert response.status_code == 200, response.text
    return response.json()["csrf_token"]


@pytest.mark.asyncio
async def test_operator_requires_admin(client, baseline):
    await _login(client, "owner@example.com", "OwnerDevPassword123!")
    response = await client.get("/api/v1/operator/sellers")
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "IDN-003"


@pytest.mark.asyncio
async def test_operator_lists_sellers_and_updates_verification(client, baseline):
    csrf = await _login(client, "admin@example.com", "AdminDevPassword123!")
    sellers = await client.get("/api/v1/operator/sellers")
    assert sellers.status_code == 200
    rows = sellers.json()
    assert len(rows) == 1
    check_id = rows[0]["verifications"][0]["id"]

    update = await client.patch(
        f"/api/v1/operator/verification-checks/{check_id}",
        json={"status": "passed", "notes": "checked in test"},
        headers={"x-csrf-token": csrf, "origin": "http://test"},
    )
    assert update.status_code == 200
    assert update.json()["status"] == "passed"

    audit = await client.get("/api/v1/operator/audit-logs")
    assert audit.status_code == 200
    actions = [row["action"] for row in audit.json()]
    assert "seller_verification.update" in actions
    assert "auth.login" in actions


@pytest.mark.asyncio
async def test_operator_mutation_requires_csrf(client, baseline):
    csrf = await _login(client, "admin@example.com", "AdminDevPassword123!")
    sellers = await client.get("/api/v1/operator/sellers")
    check_id = sellers.json()[0]["verifications"][0]["id"]
    response = await client.patch(
        f"/api/v1/operator/verification-checks/{check_id}",
        json={"status": "passed"},
        headers={"origin": "http://test"},
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "COR-002"
    assert csrf


@pytest.mark.asyncio
async def test_operator_budget_kill_switch(client, baseline):
    csrf = await _login(client, "admin@example.com", "AdminDevPassword123!")
    budgets = await client.get("/api/v1/operator/budgets")
    assert budgets.status_code == 200
    budget = budgets.json()[0]
    assert budget["is_killed"] is False

    killed = await client.post(
        f"/api/v1/operator/budgets/{budget['id']}/kill",
        json={"is_killed": True},
        headers={"x-csrf-token": csrf, "origin": "http://test"},
    )
    assert killed.status_code == 200
    assert killed.json()["is_killed"] is True

    audit = await client.get("/api/v1/operator/audit-logs")
    assert "budget.kill" in [row["action"] for row in audit.json()]
