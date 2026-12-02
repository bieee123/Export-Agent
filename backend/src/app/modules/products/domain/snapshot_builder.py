from __future__ import annotations

import hashlib
import json
from typing import Any


def build_snapshot(fields: list[dict[str, Any]]) -> tuple[dict[str, Any], str]:
    payload = {"fields": sorted(fields, key=lambda item: item["field_key"])}
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
    return payload, hashlib.sha256(encoded.encode()).hexdigest()
