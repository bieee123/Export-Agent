from __future__ import annotations

import re

from ..types import Issue, RuleResult, Severity, ValidationContext
from ._common import COMMITMENT_RE

RULE_ID = "V19"
HOLDING_RE = re.compile(r"(?i)\b(confirm|check|verify|team|follow up|tunggu|konfirmasi)\b")


def check(ctx: ValidationContext) -> RuleResult:
    if not ctx.escalation_required:
        return RuleResult(RULE_ID, [])
    issues: list[Issue] = []
    if COMMITMENT_RE.search(ctx.draft.body):
        issues.append(
            Issue(RULE_ID, Severity.FAIL, "Balasan eskalasi memuat komitmen.")
        )
    if not HOLDING_RE.search(ctx.draft.body):
        issues.append(
            Issue(RULE_ID, Severity.FAIL, "Balasan eskalasi tidak memakai pesan tunggu netral.")
        )
    return RuleResult(RULE_ID, issues)
