from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit.audit_log import write_audit
from app.core.db.rls import set_tenant_context
from app.core.errors.base import AuthError
from app.core.security.csrf import new_csrf_token
from app.core.security.passwords import hash_password, verify_password
from app.core.security.rate_limit import check_login_rate_limit
from app.core.security.tokens import create_session_token
from app.modules.identity.errors import INVALID_CREDENTIALS
from app.modules.identity.repo import user_repo

# A fixed dummy hash keeps failed logins constant-ish work for unknown emails.
_DUMMY_HASH = hash_password("not-a-real-password")


@dataclass(frozen=True)
class LoginResult:
    user: Any
    session_token: str
    csrf_token: str


async def _record_login(session: AsyncSession, user: Any, ip: str | None) -> None:
    await write_audit(
        session,
        actor_user_id=user.id,
        actor_type="user",
        organization_id=user.organization_id,
        action="auth.login",
        entity_type="user",
        entity_id=user.id,
        ip=ip,
    )


async def login_user(
    session: AsyncSession,
    *,
    email: str,
    password: str,
    ip: str | None,
) -> LoginResult:
    normalized = email.strip().lower()
    check_login_rate_limit(f"{ip or 'unknown'}:{normalized}")

    record = await user_repo.find_for_login(session, normalized)
    password_hash = record["password_hash"] if record else _DUMMY_HASH
    valid = verify_password(password, password_hash)
    if not record or not valid or record["status"] != "active":
        raise AuthError(INVALID_CREDENTIALS, "Email atau password salah.")

    await set_tenant_context(
        session,
        user_id=record["id"],
        organization_id=record["organization_id"],
        role=record["role"],
    )
    user = await user_repo.get_by_id(session, record["id"])
    if user is None:
        raise AuthError(INVALID_CREDENTIALS, "Email atau password salah.")

    await user_repo.touch_last_login(session, user.id)
    await _record_login(session, user, ip)
    token = create_session_token(
        user_id=user.id,
        organization_id=user.organization_id,
        role=user.role,
    )
    return LoginResult(user=user, session_token=token, csrf_token=new_csrf_token())


async def logout_user(
    session: AsyncSession,
    *,
    actor: Any,
    ip: str | None,
) -> None:
    await write_audit(
        session,
        actor_user_id=actor.id,
        actor_type="user",
        organization_id=actor.organization_id,
        action="auth.logout",
        entity_type="user",
        entity_id=actor.id,
        ip=ip,
    )
