from __future__ import annotations

from ..types import Issue, RuleResult, Severity, ValidationContext
from ._common import numbers_in

RULE_ID = "V02"


def _matches(field, numbers: list[float]) -> bool:
    candidates = numbers_in(field.value_text or "")
    if field.value_numeric is not None:
        candidates.append(float(field.value_numeric))
    return any(
        abs(value - candidate) < 0.011 for value in numbers for candidate in candidates
    )


def _claim_issue(claim, field) -> Issue | None:
    numbers = numbers_in(claim.text)
    if not numbers:
        return None
    if _matches(field, numbers):
        return None
    return Issue(
        RULE_ID,
        Severity.FAIL,
        "Angka klaim tidak cocok dengan snapshot.",
        claim.text,
        claim.field_key,
    )


def check(ctx: ValidationContext) -> RuleResult:
    issues: list[Issue] = []
    for claim in ctx.draft.claims:
        field = ctx.snapshot.get(claim.field_key or "")
        if field is None:
            continue
        issue = _claim_issue(claim, field)
        if issue is not None:
            issues.append(issue)
    return RuleResult(RULE_ID, issues)
