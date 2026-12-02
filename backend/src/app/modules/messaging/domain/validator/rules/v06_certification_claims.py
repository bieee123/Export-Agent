from __future__ import annotations

import re

from ..types import Issue, RuleResult, Severity, ValidationContext

RULE_ID = "V06"
CERT_RE = re.compile(r"(?i)\b(iso|certified|certificate|sgs|msds)\b")


def check(ctx: ValidationContext) -> RuleResult:
    if not CERT_RE.search(ctx.draft.body):
        return RuleResult(RULE_ID, [])
    field = ctx.snapshot.get("certifications")
    if field is not None and field.value_json and "certifications" in ctx.valid_document_keys:
        return RuleResult(RULE_ID, [])
    return RuleResult(
        RULE_ID,
        [Issue(RULE_ID, Severity.FAIL, "Klaim sertifikasi tanpa dokumen sah.")],
    )
