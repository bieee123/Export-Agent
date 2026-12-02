from __future__ import annotations

from ..types import Issue, RuleResult, Severity, ValidationContext
from ._common import ABSOLUTE_RE, SUPERLATIVE_RE

RULE_ID = "V07"


def check(ctx: ValidationContext) -> RuleResult:
    issues: list[Issue] = []
    for match in ABSOLUTE_RE.finditer(ctx.draft.body):
        issues.append(
            Issue(RULE_ID, Severity.FAIL, "Klaim absolut tidak diizinkan.", match.group(0))
        )
    for match in SUPERLATIVE_RE.finditer(ctx.draft.body):
        issues.append(
            Issue(RULE_ID, Severity.WARN, "Superlatif perlu tinjauan.", match.group(0))
        )
    return RuleResult(RULE_ID, issues)
