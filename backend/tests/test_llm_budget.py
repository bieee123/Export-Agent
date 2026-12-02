from __future__ import annotations

from decimal import Decimal

import pytest
from sqlalchemy import select

from app.core.db.rls import set_tenant_context
from app.core.db.session import SessionLocal
from app.core.errors.base import BudgetExceededError
from app.gateways.llm.client import call_llm
from app.modules.ai_ops.repo.models import BudgetLimit, LlmRun


@pytest.mark.asyncio
async def test_llm_budget_blocks_then_records_success(admin_session, baseline):
    with admin_session.begin():
        budget = admin_session.scalar(
            select(BudgetLimit).where(BudgetLimit.organization_id == baseline["org_id"])
        )
        budget.limit_usd = Decimal("0")

    async with SessionLocal() as session:
        async with session.begin():
            await set_tenant_context(
                session,
                user_id=baseline["owner_id"],
                organization_id=baseline["org_id"],
                role="seller_owner",
            )
            with pytest.raises(BudgetExceededError):
                await call_llm(
                    session,
                    purpose="other",
                    prompt="hello",
                    organization_id=baseline["org_id"],
                )

    with admin_session.begin():
        runs = admin_session.scalars(select(LlmRun)).all()
        assert runs[-1].status == "blocked_by_budget"
        budget = admin_session.scalar(
            select(BudgetLimit).where(BudgetLimit.organization_id == baseline["org_id"])
        )
        budget.limit_usd = Decimal("1")

    async with SessionLocal() as session:
        async with session.begin():
            await set_tenant_context(
                session,
                user_id=baseline["owner_id"],
                organization_id=baseline["org_id"],
                role="seller_owner",
            )
            result = await call_llm(
                session,
                purpose="other",
                prompt="hello budget",
                organization_id=baseline["org_id"],
            )
            assert result.text.startswith("[stub:")

    with admin_session.begin():
        runs = admin_session.scalars(select(LlmRun)).all()
        assert runs[-1].status == "success"
        budget = admin_session.scalar(
            select(BudgetLimit).where(BudgetLimit.organization_id == baseline["org_id"])
        )
        assert budget.spent_usd > 0
