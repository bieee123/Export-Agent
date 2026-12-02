from __future__ import annotations

from ..types import Issue, RuleResult, Severity, ValidationContext

RULE_ID = "V13"


def check(ctx: ValidationContext) -> RuleResult:
    if ctx.draft.language == ctx.target_language:
        return RuleResult(RULE_ID, [])
    return RuleResult(
        RULE_ID,
        [
            Issue(
                RULE_ID,
                Severity.WARN,
                f"Bahasa pesan {ctx.draft.language} berbeda dari target {ctx.target_language}.",
            )
        ],
    )
