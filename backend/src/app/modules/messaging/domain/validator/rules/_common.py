from __future__ import annotations

import re
from urllib.parse import urlparse

from app.modules.messaging.domain.validator.types import ValidationContext

NUMBER_RE = re.compile(r"\b\d+(?:[.,]\d+)?\b")
URL_RE = re.compile(r"https?://[^\s)>\]]+")
COMMITMENT_RE = re.compile(
    r"(?i)\b(price|pricing|discount|quotation|quote|usd|incoterms?|fob|cif|cfr|exw|ddp|"
    r"payment terms?|l/c|t/t|letter of credit|contract|agreement|guarantee|guaranteed|"
    r"warranty|delivery by|deliver by|exclusive|deposit|advance payment|bank transfer)\b"
)
ABSOLUTE_RE = re.compile(
    r"(?i)\b(100%|guaranteed|always|never|cheapest|termurah|dijamin|best price)\b"
)
SUPERLATIVE_RE = re.compile(r"(?i)\b(best|terbaik|top)\b")
PLACEHOLDER_RE = re.compile(r"\{\{[^}]+\}\}|\[\[[^\]]+\]\]")


def numbers_in(text: str) -> list[float]:
    values = []
    for raw in NUMBER_RE.findall(text):
        try:
            values.append(float(raw.replace(",", ".")))
        except ValueError:
            continue
    return values


def field_number(ctx: ValidationContext, field_key: str) -> float | None:
    field = ctx.snapshot.get(field_key)
    return field.value_numeric if field else None


def link_hosts(text: str) -> list[str]:
    hosts = []
    for raw in URL_RE.findall(text):
        host = (urlparse(raw).hostname or "").lower()
        if host:
            hosts.append(host)
    return hosts


def has_optout(text: str) -> bool:
    lowered = text.lower()
    return "unsubscribe" in lowered or "opt out" in lowered or "stop" in lowered
