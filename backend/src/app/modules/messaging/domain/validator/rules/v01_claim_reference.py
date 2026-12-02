from __future__ import annotations

from ..types import Issue, RuleResult, Severity, ValidationContext

RULE_ID = "V01"


def check(ctx: ValidationContext) -> RuleResult:
    issues: list[Issue] = []
    for claim in ctx.draft.claims:
        if claim.type == "product_fact":
            if claim.field_key not in ctx.snapshot:
                issues.append(
                    Issue(
                        RULE_ID,
                        Severity.FAIL,
                        "Klaim produk tanpa field terkonfirmasi.",
                        claim.text,
                    )
                )
            continue
        if claim.type == "buyer_fact":
            if claim.evidence_id not in ctx.buyer_evidence_ids:
                issues.append(
                    Issue(RULE_ID, Severity.FAIL, "Klaim buyer tanpa bukti.", claim.text)
                )
            continue
        issues.append(
            Issue(RULE_ID, Severity.FAIL, "Tipe klaim tidak dikenal.", claim.text)
        )
    return RuleResult(RULE_ID, issues)
