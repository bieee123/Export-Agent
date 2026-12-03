from __future__ import annotations

import pytest
from sqlalchemy import select

from app.config.settings import get_settings
from app.modules.identity.repo.models import Organization, User
from tests.auth_helpers import auth_headers


@pytest.mark.asyncio
async def test_bridge_token_returns_current_user(client, baseline):
    response = await client.get(
        "/api/v1/auth/me", headers=auth_headers("owner@example.com")
    )
    assert response.status_code == 200
    body = response.json()
    assert body["user"]["email"] == "owner@example.com"
    assert body["user"]["role"] == "seller_owner"
    assert body["organization"]["name"] == "Demo Exporter"


@pytest.mark.asyncio
async def test_missing_or_invalid_token_is_rejected(client, baseline):
    assert (await client.get("/api/v1/auth/me")).status_code == 401
    response = await client.get(
        "/api/v1/auth/me", headers={"authorization": "Bearer invalid"}
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "IDN-002"


@pytest.mark.asyncio
async def test_internal_register_creates_and_rolls_back(client, baseline, admin_session):
    secret = get_settings().auth_bridge_secret
    email = "new-seller@example.com"
    response = await client.post(
        "/api/v1/internal/register",
        headers={"x-internal-secret": secret},
        json={"company_name": "New Exporter", "email": email, "country_code": "ID"},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["role"] == "seller_owner"

    with admin_session.begin():
        user = admin_session.scalar(select(User).where(User.email == email))
        assert user is not None
        assert user.organization_id is not None
        assert admin_session.get(Organization, user.organization_id) is not None
        user_id = user.id

    duplicate = await client.post(
        "/api/v1/internal/register",
        headers={"x-internal-secret": secret},
        json={"company_name": "New Exporter", "email": email, "country_code": "ID"},
    )
    assert duplicate.status_code == 409

    rollback = await client.post(
        "/api/v1/internal/register/rollback",
        headers={"x-internal-secret": secret},
        json={"user_id": str(user_id)},
    )
    assert rollback.status_code == 204
    with admin_session.begin():
        assert admin_session.scalar(select(User).where(User.id == user_id)) is None


@pytest.mark.asyncio
async def test_internal_register_requires_secret(client, baseline):
    response = await client.post(
        "/api/v1/internal/register",
        json={"company_name": "No Secret", "email": "no-secret@example.com"},
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "IDN-011"
