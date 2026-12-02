from __future__ import annotations

import time
from collections import deque

from app.config.settings import get_settings
from app.core.errors.base import AppError

# shortcut: in-process login rate limit; replace with shared store before multi-worker.
_attempts: dict[str, deque[float]] = {}


def check_login_rate_limit(key: str) -> None:
    settings = get_settings()
    now = time.monotonic()
    window = settings.login_rate_window_seconds
    bucket = _attempts.setdefault(key, deque())
    while bucket and now - bucket[0] > window:
        bucket.popleft()
    if len(bucket) >= settings.login_rate_limit:
        raise AppError(
            "IDN-006",
            "Terlalu banyak percobaan login. Coba lagi nanti.",
            status_code=429,
        )
    bucket.append(now)


def reset_login_rate_limit() -> None:
    _attempts.clear()
