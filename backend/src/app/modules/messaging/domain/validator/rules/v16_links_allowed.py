from __future__ import annotations

from ..types import Issue, RuleResult, Severity, ValidationContext
from ._common import link_hosts

RULE_ID = "V16"


def check(ctx: ValidationContext) -> RuleResult:
    issues: list[Issue] = []
    for host in link_hosts(ctx.draft.body):
        if host not in ctx.allowed_link_hosts:
            issues.append(Issue(RULE_ID, Severity.FAIL, "Tautan ke domain tidak diizinkan.", host))
    return RuleResult(RULE_ID, issues)
