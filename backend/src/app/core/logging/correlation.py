from __future__ import annotations

from contextvars import ContextVar

correlation_id: ContextVar[str] = ContextVar("correlation_id", default="")


def set_correlation_id(value: str) -> None:
    correlation_id.set(value)


def get_correlation_id() -> str:
    return correlation_id.get()
