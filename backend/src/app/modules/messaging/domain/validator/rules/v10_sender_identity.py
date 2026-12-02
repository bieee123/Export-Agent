from __future__ import annotations

from ..types import Issue, RuleResult, Severity, ValidationContext

RULE_ID = "V10"


def check(ctx: ValidationContext) -> RuleResult:
    body = ctx.draft.body.lower()
    missing = []
    if not ctx.sender_name or ctx.sender_name.lower() not in body:
        missing.append("nama pengirim")
    if not ctx.sender_company or ctx.sender_company.lower() not in body:
        missing.append("perusahaan")
    if not missing:
        return RuleResult(RULE_ID, [])
    return RuleResult(
        RULE_ID,
        [Issue(RULE_ID, Severity.FAIL, f"Identitas pengirim tidak lengkap: {', '.join(missing)}.")],
    )
