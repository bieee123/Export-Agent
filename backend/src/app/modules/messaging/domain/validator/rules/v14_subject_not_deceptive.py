from __future__ import annotations

import re

from ..types import Issue, RuleResult, Severity, ValidationContext

RULE_ID = "V14"
DECEPTIVE_RE = re.compile(r"(?i)^(re|fwd):|urgent|act now|free money")


def check(ctx: ValidationContext) -> RuleResult:
    match = DECEPTIVE_RE.search(ctx.draft.subject)
    if not match:
        return RuleResult(RULE_ID, [])
    return RuleResult(
        RULE_ID,
        [Issue(RULE_ID, Severity.FAIL, "Subjek berpotensi menipu.", match.group(0))],
    )
