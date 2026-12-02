from __future__ import annotations

from ..types import Issue, RuleResult, Severity, ValidationContext

RULE_ID = "V12"


def check(ctx: ValidationContext) -> RuleResult:
    if ctx.draft.body.count("?") <= 1:
        return RuleResult(RULE_ID, [])
    return RuleResult(
        RULE_ID,
        [Issue(RULE_ID, Severity.WARN, "Pesan memuat lebih dari satu CTA/pertanyaan.")],
    )
