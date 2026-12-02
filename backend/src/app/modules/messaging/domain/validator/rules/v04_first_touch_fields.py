from __future__ import annotations

from ..types import Issue, RuleResult, Severity, ValidationContext

RULE_ID = "V04"


def check(ctx: ValidationContext) -> RuleResult:
    if ctx.purpose != "first_touch":
        return RuleResult(RULE_ID, [])
    issues: list[Issue] = []
    for claim in ctx.draft.claims:
        field = ctx.snapshot.get(claim.field_key or "")
        if field is not None and not field.allow_in_first_touch:
            issues.append(
                Issue(
                    RULE_ID,
                    Severity.FAIL,
                    "Field tidak boleh dipakai di pesan pertama.",
                    claim.text,
                    claim.field_key,
                )
            )
    return RuleResult(RULE_ID, issues)
