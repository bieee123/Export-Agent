from __future__ import annotations

from ..types import Issue, RuleResult, Severity, ValidationContext
from ._common import has_optout

RULE_ID = "V09"


def check(ctx: ValidationContext) -> RuleResult:
    if has_optout(ctx.draft.body):
        return RuleResult(RULE_ID, [])
    return RuleResult(
        RULE_ID,
        [Issue(RULE_ID, Severity.FAIL, "Footer opt-out tidak ditemukan.")],
    )
