from __future__ import annotations

from ..types import Issue, RuleResult, Severity, ValidationContext

RULE_ID = "V08"


def check(ctx: ValidationContext) -> RuleResult:
    issues: list[Issue] = []
    for claim in ctx.draft.claims:
        if claim.type == "buyer_fact" and claim.evidence_id not in ctx.buyer_evidence_ids:
            issues.append(
                Issue(
                    RULE_ID,
                    Severity.FAIL,
                    "Fakta buyer tanpa bukti bersumber.",
                    claim.text,
                )
            )
    return RuleResult(RULE_ID, issues)
