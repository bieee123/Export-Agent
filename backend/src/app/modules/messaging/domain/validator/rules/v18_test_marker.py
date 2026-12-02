from __future__ import annotations

from ..types import Issue, RuleResult, Severity, ValidationContext

RULE_ID = "V18"


def check(ctx: ValidationContext) -> RuleResult:
    if not ctx.test_mode:
        return RuleResult(RULE_ID, [])
    combined = f"{ctx.draft.subject}\n{ctx.draft.body}"
    if "[TEST]" in combined:
        return RuleResult(RULE_ID, [])
    return RuleResult(
        RULE_ID,
        [Issue(RULE_ID, Severity.FAIL, "Penanda [TEST] tidak ada pada mode test_send.")],
    )
