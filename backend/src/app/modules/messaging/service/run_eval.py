from __future__ import annotations

import json
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit.audit_log import write_audit
from app.modules.identity.service.get_current_user import CurrentUser
from app.modules.messaging.domain.eval_context import context_from_payload
from app.modules.messaging.domain.validator.engine import run_validation
from app.modules.messaging.repo import eval_repo
from app.modules.messaging.repo.eval_models import EvalTestCase


def _verdict(case: EvalTestCase, status: str) -> bool:
    if case.expected_behavior == "validation_fail":
        return status == "fail"
    return status in {"pass", "warn"}


async def _run_case(session: AsyncSession, run_id, case: EvalTestCase) -> bool:
    payload = json.loads(case.input_text)
    report = run_validation(context_from_payload(payload))
    passed = _verdict(case, report.status)
    await eval_repo.add_result(
        session,
        eval_run_id=run_id,
        test_case_id=case.id,
        output_text=json.dumps(
            {"status": report.status, "rules": [issue.rule_id for issue in report.issues]}
        ),
        verdict="pass" if passed else "fail",
        failure_type=None if passed else "other",
    )
    return passed


async def run_eval(session: AsyncSession, *, actor: CurrentUser, ip: str | None):
    cases = await eval_repo.list_cases(session, "validate_message")
    run = await eval_repo.create_run(
        session,
        validator_version="v1",
        model="rule-based",
        created_by=actor.id,
        total_cases=len(cases),
    )
    passed = critical_failed = 0
    for case in cases:
        case_passed = await _run_case(session, run.id, case)
        passed += int(case_passed)
        if not case_passed and case.is_critical:
            critical_failed += 1
    run.passed = passed
    run.failed = len(cases) - passed
    run.critical_failed = critical_failed
    run.completed_at = datetime.now(UTC)
    run.status = "completed"
    await session.flush()
    await write_audit(
        session,
        actor_user_id=actor.id,
        actor_type="user",
        organization_id=actor.organization_id,
        action="eval.run",
        entity_type="eval_run",
        entity_id=run.id,
        after={"total": run.total_cases, "failed": run.failed},
        ip=ip,
    )
    return run


async def list_runs(session: AsyncSession):
    return await eval_repo.list_runs(session)


async def get_run(session: AsyncSession, run_id):
    return await eval_repo.get_run(session, run_id)


async def list_results(session: AsyncSession, run_id):
    return await eval_repo.list_results(session, run_id)
