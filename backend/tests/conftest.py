from __future__ import annotations

import os
import subprocess
import sys
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session

os.environ["DATABASE_URL"] = (
    "postgresql+asyncpg://export_app:export_app_dev@localhost:5432/export_agent_test"
)
os.environ["ADMIN_DATABASE_URL"] = (
    "postgresql+psycopg://postgres:postgres@localhost:5432/export_agent_test"
)
os.environ["SECRET_KEY"] = "test-secret-key-that-is-long-enough-123456"
os.environ["AUTH_BRIDGE_SECRET"] = "test-bridge-secret-that-is-long-enough-123456"
os.environ["COOKIE_SECURE"] = "false"
os.environ["ALLOWED_ORIGIN"] = "http://test"
os.environ["LLM_PROVIDER"] = "stub"
os.environ["LLM_MODEL"] = "stub-1"
os.environ["LLM_COST_PER_1K_USD"] = "1.0"
os.environ["SEED_ADMIN_PASSWORD"] = "AdminDevPassword123!"
os.environ["SEED_OWNER_PASSWORD"] = "OwnerDevPassword123!"

from app.core.security.passwords import hash_password  # noqa: E402
from app.core.security.rate_limit import reset_login_rate_limit  # noqa: E402
from app.main import app  # noqa: E402
from app.modules.ai_ops.repo.models import BudgetLimit  # noqa: E402
from app.modules.identity.repo.models import (  # noqa: E402
    Organization,
    SellerVerification,
    User,
)

BACKEND_ROOT = Path(__file__).resolve().parents[1]
ADMIN_URL = os.environ["ADMIN_DATABASE_URL"]


@pytest.fixture(scope="session")
def admin_engine():
    return create_engine(ADMIN_URL)


@pytest.fixture(scope="session", autouse=True)
def migrated_db():
    env = os.environ.copy()
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND_ROOT,
        env=env,
        check=True,
        capture_output=True,
    )


@pytest.fixture(autouse=True)
def clean_db(admin_engine, migrated_db):
    with admin_engine.begin() as connection:
        connection.execute(
            text(
                "TRUNCATE organizations, users, seller_verifications, audit_logs, "
                "llm_runs, budget_limits, demo_requests RESTART IDENTITY CASCADE"
            )
        )
    reset_login_rate_limit()


@pytest.fixture
def baseline(admin_engine):
    with Session(admin_engine) as session, session.begin():
        org = Organization(
            name="Demo Exporter",
            country_code="ID",
            status="pending",
            stage="pilot",
        )
        session.add(org)
        session.flush()
        admin = User(
            email="admin@example.com",
            password_hash=hash_password("AdminDevPassword123!"),
            role="platform_admin",
            status="active",
        )
        owner = User(
            email="owner@example.com",
            password_hash=hash_password("OwnerDevPassword123!"),
            role="seller_owner",
            status="active",
            organization_id=org.id,
        )
        session.add_all([admin, owner])
        session.add_all(
            SellerVerification(organization_id=org.id, check_type=check_type)
            for check_type in (
                "nib",
                "website_ownership",
                "business_address",
                "export_history",
                "owner_identity",
            )
        )
        today = datetime.now(UTC).date()
        session.add_all(
            [
                BudgetLimit(
                    scope="organization",
                    organization_id=org.id,
                    period="daily",
                    period_start=today,
                    limit_usd=Decimal("1.000000"),
                    spent_usd=Decimal("0"),
                ),
                BudgetLimit(
                    scope="global",
                    organization_id=None,
                    period="daily",
                    period_start=today,
                    limit_usd=Decimal("1.000000"),
                    spent_usd=Decimal("0"),
                ),
            ]
        )
        session.flush()
        return {
            "org_id": org.id,
            "admin_id": admin.id,
            "owner_id": owner.id,
        }


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={"origin": "http://test"},
    ) as http:
        yield http


@pytest.fixture
def app_engine():
    from app.core.db.session import engine

    return engine


@pytest.fixture
def admin_session(admin_engine):
    with Session(admin_engine) as session:
        yield session
