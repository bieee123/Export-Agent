from __future__ import annotations

import pytest
from sqlalchemy import select

from app.core.db.rls import set_tenant_context
from app.core.db.session import SessionLocal
from app.modules.identity.repo.models import Organization, User


@pytest.fixture
def two_tenants(admin_session):
    with admin_session.begin():
        org_a = Organization(name="Tenant A", country_code="ID", status="verified")
        org_b = Organization(name="Tenant B", country_code="ID", status="verified")
        admin_session.add_all([org_a, org_b])
        admin_session.flush()
        user_a = User(
            email="a@example.com",
            password_hash="x",
            role="seller_owner",
            status="active",
            organization_id=org_a.id,
        )
        user_b = User(
            email="b@example.com",
            password_hash="x",
            role="seller_owner",
            status="active",
            organization_id=org_b.id,
        )
        admin_session.add_all([user_a, user_b])
        admin_session.flush()
        return {"a": org_a.id, "b": org_b.id, "user_a": user_a.id}


@pytest.mark.asyncio
async def test_rls_isolates_organizations_and_users(two_tenants):
    async with SessionLocal() as session:
        async with session.begin():
            await set_tenant_context(
                session,
                user_id=two_tenants["user_a"],
                organization_id=two_tenants["a"],
                role="seller_owner",
            )
            orgs = (await session.execute(select(Organization))).scalars().all()
            users = (await session.execute(select(User))).scalars().all()
            assert [org.id for org in orgs] == [two_tenants["a"]]
            assert [user.id for user in users] == [two_tenants["user_a"]]


@pytest.mark.asyncio
async def test_rls_blocks_cross_tenant_insert(admin_session, two_tenants):
    async with SessionLocal() as session:
        async with session.begin():
            await set_tenant_context(
                session,
                user_id=two_tenants["user_a"],
                organization_id=two_tenants["a"],
                role="seller_owner",
            )
            session.add(
                User(
                    email="intruder@example.com",
                    password_hash="x",
                    role="seller_owner",
                    status="active",
                    organization_id=two_tenants["b"],
                )
            )
            with pytest.raises(Exception) as exc:
                await session.flush()
            assert "row-level security" in str(exc.value).lower()
