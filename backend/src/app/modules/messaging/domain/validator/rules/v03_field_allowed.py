from __future__ import annotations

from ..types import Issue, RuleResult, Severity, ValidationContext

RULE_ID = "V03"


def check(ctx: ValidationContext) -> RuleResult:
    issues: list[Issue] = []
    for claim in ctx.draft.claims:
        field = ctx.snapshot.get(claim.field_key or "")
        if field is not None and not field.allow_in_messages:
            issues.append(
                Issue(
                    RULE_ID,
                    Severity.FAIL,
                    "Field tidak boleh dipakai di pesan.",
                    claim.text,
                    claim.field_key,
                )
            )
    return RuleResult(RULE_ID, issues)
