from __future__ import annotations

from ..types import Issue, RuleResult, Severity, ValidationContext
from ._common import PLACEHOLDER_RE

RULE_ID = "V17"


def check(ctx: ValidationContext) -> RuleResult:
    issues: list[Issue] = []
    for match in PLACEHOLDER_RE.finditer(f"{ctx.draft.subject}\n{ctx.draft.body}"):
        issues.append(Issue(RULE_ID, Severity.FAIL, "Placeholder belum terisi.", match.group(0)))
    return RuleResult(RULE_ID, issues)
