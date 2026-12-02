from __future__ import annotations

import pytest

from app.modules.messaging.domain.eval_case_groups import build_cases
from app.modules.messaging.repo.eval_models import EvalTestCase


@pytest.fixture
def eval_cases(admin_session):
    with admin_session.begin():
        for case in build_cases():
            admin_session.add(
                EvalTestCase(
                    purpose=case["purpose"],
                    input_text=case["input_text"],
                    expected_behavior=case["expected_behavior"],
                    expected_notes=case["expected_notes"],
                    tags=case["tags"],
                    is_critical=case["is_critical"],
                )
            )


@pytest.mark.asyncio
async def test_operator_runs_eval_harness(client, baseline, eval_cases):
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin@example.com", "password": "AdminDevPassword123!"},
    )
    csrf = login.json()["csrf_token"]
    response = await client.post(
        "/api/v1/operator/eval-runs",
        headers={"x-csrf-token": csrf, "origin": "http://test"},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["total_cases"] == 134
    assert body["failed"] == 0
    assert body["critical_failed"] == 0
    assert body["status"] == "completed"

    runs = await client.get("/api/v1/operator/eval-runs")
    assert runs.status_code == 200
    assert len(runs.json()) == 1
    results = await client.get(f"/api/v1/operator/eval-runs/{body['id']}/results")
    assert results.status_code == 200
    assert len(results.json()) == 134
