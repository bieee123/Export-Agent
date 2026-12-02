from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_login_me_logout(client, baseline):
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "OwnerDevPassword123!"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["user"]["email"] == "owner@example.com"
    assert body["user"]["role"] == "seller_owner"
    assert body["csrf_token"]
    cookies = response.headers.get_list("set-cookie")
    assert any("session=" in value and "HttpOnly" in value for value in cookies)
    assert any("SameSite=lax" in value for value in cookies)

    me = await client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["organization"]["name"] == "Demo Exporter"

    logout = await client.post(
        "/api/v1/auth/logout",
        headers={"x-csrf-token": body["csrf_token"], "origin": "http://test"},
    )
    assert logout.status_code == 204
    assert (await client.get("/api/v1/auth/me")).status_code == 401


@pytest.mark.asyncio
async def test_login_rejects_bad_password(client, baseline):
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "wrong-password"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "IDN-001"
    assert "session" not in client.cookies


@pytest.mark.asyncio
async def test_login_rate_limit(client, baseline):
    for _ in range(5):
        await client.post(
            "/api/v1/auth/login",
            json={"email": "owner@example.com", "password": "wrong-password"},
        )
    response = await client.post(
        "/api/v1/auth/login",
        json={"email": "owner@example.com", "password": "wrong-password"},
    )
    assert response.status_code == 429
    assert response.json()["error"]["code"] == "IDN-006"
