from __future__ import annotations

import os
from datetime import UTC, datetime
from decimal import Decimal

from dotenv import load_dotenv
from market_seed import seed_market
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.config.settings import get_settings
from app.core.security.passwords import hash_password, validate_password_strength
from app.modules.ai_ops.repo.models import BudgetLimit
from app.modules.identity.repo.models import Organization, SellerVerification, User
from app.modules.messaging.domain.eval_case_groups import build_cases
from app.modules.messaging.repo.eval_models import EvalTestCase

load_dotenv()

CHECK_TYPES = (
    "nib",
    "website_ownership",
    "business_address",
    "export_history",
    "owner_identity",
)


def _seed_eval_cases(session: Session) -> None:
    if session.scalar(select(func.count()).select_from(EvalTestCase)):
        return
    for case in build_cases():
        session.add(
            EvalTestCase(
                purpose=case["purpose"],
                input_text=case["input_text"],
                expected_behavior=case["expected_behavior"],
                expected_notes=case["expected_notes"],
                tags=case["tags"],
                is_critical=case["is_critical"],
            )
        )


def main() -> None:
    settings = get_settings()
    admin_password = os.environ.get("SEED_ADMIN_PASSWORD", "")
    owner_password = os.environ.get("SEED_OWNER_PASSWORD", "")
    if not admin_password or not owner_password:
        raise SystemExit("Set SEED_ADMIN_PASSWORD and SEED_OWNER_PASSWORD first.")
    validate_password_strength(admin_password)
    validate_password_strength(owner_password)

    engine = create_engine(settings.admin_database_url)
    with Session(engine) as session, session.begin():
        admin = session.scalar(select(User).where(User.email == "admin@example.com"))
        if admin is None:
            session.add(
                User(
                    email="admin@example.com",
                    password_hash=hash_password(admin_password),
                    role="platform_admin",
                    status="active",
                    organization_id=None,
                )
            )

        org = session.scalar(
            select(Organization).where(Organization.name == "Demo Exporter")
        )
        if org is None:
            org = Organization(
                name="Demo Exporter",
                country_code="ID",
                website_url="https://example.com",
                status="pending",
                stage="pilot",
            )
            session.add(org)
            session.flush()

        owner = session.scalar(select(User).where(User.email == "owner@example.com"))
        if owner is None:
            session.add(
                User(
                    email="owner@example.com",
                    password_hash=hash_password(owner_password),
                    role="seller_owner",
                    status="active",
                    organization_id=org.id,
                )
            )

        existing_checks = {
            row.check_type
            for row in session.scalars(
                select(SellerVerification).where(
                    SellerVerification.organization_id == org.id
                )
            )
        }
        for check_type in CHECK_TYPES:
            if check_type not in existing_checks:
                session.add(
                    SellerVerification(
                        organization_id=org.id,
                        check_type=check_type,
                        status="pending",
                    )
                )

        today = datetime.now(UTC).date()
        budget = session.scalar(
            select(BudgetLimit).where(
                BudgetLimit.organization_id == org.id,
                BudgetLimit.period == "daily",
                BudgetLimit.period_start == today,
            )
        )
        if budget is None:
            session.add(
                BudgetLimit(
                    scope="organization",
                    organization_id=org.id,
                    period="daily",
                    period_start=today,
                    limit_usd=Decimal("1.000000"),
                    spent_usd=Decimal("0"),
                )
            )
        global_budget = session.scalar(
            select(BudgetLimit).where(
                BudgetLimit.scope == "global",
                BudgetLimit.organization_id.is_(None),
                BudgetLimit.period == "daily",
                BudgetLimit.period_start == today,
            )
        )
        if global_budget is None:
            session.add(
                BudgetLimit(
                    scope="global",
                    organization_id=None,
                    period="daily",
                    period_start=today,
                    limit_usd=Decimal("1.000000"),
                    spent_usd=Decimal("0"),
                )
            )
        _seed_eval_cases(session)
        seed_market(session)

    engine.dispose()
    print("Seed complete.")
    print("Admin: admin@example.com")
    print("Seller owner: owner@example.com")
    print("Passwords: from SEED_* environment variables.")


if __name__ == "__main__":
    main()
