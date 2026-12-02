from __future__ import annotations

from .registry import get_rules
from .types import Severity, ValidationContext, ValidationReport


def run_validation(ctx: ValidationContext) -> ValidationReport:
    issues = []
    checks = []
    for rule in get_rules():
        result = rule.check(ctx)
        issues.extend(result.issues)
        checks.append(
            {
                "rule_id": result.rule_id,
                "issues": [
                    {
                        "severity": issue.severity.value,
                        "message": issue.message,
                        "excerpt": issue.excerpt,
                        "field_key": issue.field_key,
                    }
                    for issue in result.issues
                ],
            }
        )
    severities = {issue.severity for issue in issues}
    if Severity.FAIL in severities:
        status = "fail"
    elif Severity.WARN in severities:
        status = "warn"
    else:
        status = "pass"
    return ValidationReport(status=status, checks=checks, issues=issues)
