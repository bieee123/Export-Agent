from __future__ import annotations

from typing import Any


class AppError(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        *,
        status_code: int = 400,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}


class AuthError(AppError):
    def __init__(self, code: str, message: str, *, status_code: int = 401) -> None:
        super().__init__(code, message, status_code=status_code)


class PermissionDeniedError(AppError):
    def __init__(self, code: str = "COR-003", message: str = "Akses ditolak.") -> None:
        super().__init__(code, message, status_code=403)


class NotFoundError(AppError):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(code, message, status_code=404)


class BudgetExceededError(AppError):
    def __init__(self, message: str = "Anggaran LLM tidak mencukupi.") -> None:
        super().__init__("AIO-001", message, status_code=429)
