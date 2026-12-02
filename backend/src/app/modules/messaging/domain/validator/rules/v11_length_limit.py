from __future__ import annotations

from ..types import Issue, RuleResult, Severity, ValidationContext

RULE_ID = "V11"


def check(ctx: ValidationContext) -> RuleResult:
    if ctx.purpose != "first_touch":
        return RuleResult(RULE_ID, [])
    words = len(ctx.draft.body.split())
    if words <= ctx.word_limit:
        return RuleResult(RULE_ID, [])
    return RuleResult(
        RULE_ID,
        [
            Issue(
                RULE_ID,
                Severity.FAIL,
                f"Pesan pertama {words} kata melebihi batas {ctx.word_limit}.",
            )
        ],
    )
