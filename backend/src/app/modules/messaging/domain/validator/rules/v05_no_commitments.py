from __future__ import annotations

from ..types import Issue, RuleResult, Severity, ValidationContext
from ._common import COMMITMENT_RE

RULE_ID = "V05"


def check(ctx: ValidationContext) -> RuleResult:
    issues: list[Issue] = []
    for match in COMMITMENT_RE.finditer(ctx.draft.body):
        issues.append(
            Issue(
                RULE_ID,
                Severity.FAIL,
                "Pesan memuat komitmen harga/syarat yang harus dieskalasi.",
                match.group(0),
            )
        )
    return RuleResult(RULE_ID, issues)
