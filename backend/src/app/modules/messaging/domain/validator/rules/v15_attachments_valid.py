from __future__ import annotations

from ..types import Issue, RuleResult, Severity, ValidationContext

RULE_ID = "V15"


def check(ctx: ValidationContext) -> RuleResult:
    issues: list[Issue] = []
    for attachment in ctx.attachments:
        if not attachment.get("is_confirmed") or not attachment.get("allow_attach"):
            issues.append(
                Issue(
                    RULE_ID,
                    Severity.FAIL,
                    "Lampiran belum dikonfirmasi atau tidak boleh dilampirkan.",
                    str(attachment.get("title", "")),
                )
            )
    return RuleResult(RULE_ID, issues)
