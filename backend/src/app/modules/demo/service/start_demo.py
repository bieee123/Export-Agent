from __future__ import annotations

from datetime import UTC, datetime, timedelta
from decimal import Decimal
from urllib.parse import urlparse
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.config.settings import get_settings
from app.core.audit.audit_log import hash_ip, write_audit
from app.core.db.rls import set_tenant_context
from app.core.errors.base import AppError
from app.core.http.ssrf_guard import assert_url_allowed
from app.core.logging.logger import get_logger
from app.gateways.captcha.verify import verify_captcha
from app.modules.demo.repo import demo_repo
from app.modules.demo.repo.models import DemoRequest
from app.modules.demo.service.run_demo_pipeline import run_demo_pipeline

logger = get_logger(__name__)
RETENTION_DAYS = 30


def _domain(url: str) -> str:
    host = (urlparse(url).hostname or "").lower().rstrip(".")
    return host[4:] if host.startswith("www.") else host


def _failure(exc: AppError) -> tuple[str, str]:
    if exc.code == "DEM-005":
        return "blocked", exc.message
    if exc.code.startswith(("AIO", "GWY")):
        return "blocked", "Kapasitas demo sedang penuh. Coba lagi nanti."
    return "failed", exc.message


async def _copy_cached(
    session: AsyncSession,
    cached,
    *,
    website_url: str,
    domain: str,
    ip_hash: str,
    expires_at: datetime,
) -> DemoRequest:
    row = await demo_repo.create(
        session, website_url=website_url, domain=domain, ip_hash=ip_hash, expires_at=expires_at
    )
    row.status = "completed"
    row.cached = True
    row.product_guess = cached.product_guess
    row.hs_code_id = cached.hs_code_id
    row.top_countries = cached.top_countries
    row.country_scores = cached.country_scores
    row.llm_cost_usd = Decimal("0")
    await session.flush()
    return row


async def _check_limits(
    session: AsyncSession, *, ip_hash: str, domain: str, now: datetime
) -> None:
    settings = get_settings()
    day_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    ip_count = await demo_repo.count_since(
        session, since=day_start, ip_hash=ip_hash
    )
    if ip_count >= settings.demo_ip_daily_limit:
        raise AppError("DEM-004", "Batas demo harian tercapai. Coba besok.", status_code=429)
    domain_count = await demo_repo.count_since(
        session, since=day_start, domain=domain
    )
    if domain_count >= settings.demo_domain_daily_limit:
        raise AppError("DEM-004", "Batas demo harian tercapai. Coba besok.", status_code=429)


async def _record(session: AsyncSession, row, action: str, ip: str | None) -> None:
    await write_audit(
        session,
        actor_user_id=None,
        actor_type="system",
        organization_id=None,
        action=action,
        entity_type="demo_request",
        entity_id=row.id,
        ip=ip,
    )


async def _run(session: AsyncSession, row: DemoRequest, ip: str | None) -> DemoRequest:
    row.status = "running"
    # Demo has no tenant; system context is required for llm_runs, budgets, and audits.
    await set_tenant_context(
        session, user_id=UUID(int=0), organization_id=None, role="platform_admin"
    )
    await _record(session, row, "demo.started", ip)
    try:
        result = await run_demo_pipeline(session, demo_id=row.id, url=row.website_url)
    except AppError as exc:
        row.status, row.error = _failure(exc)
        await _record(session, row, "demo.failed", ip)
        await session.flush()
        return row
    except Exception:
        logger.exception("demo pipeline failed", extra={"entity_id": str(row.id)})
        row.status = "failed"
        row.error = "Demo gagal diproses."
        await session.flush()
        return row
    row.status = "completed"
    row.product_guess = result.product_guess
    row.hs_code_id = result.hs_code.id
    row.top_countries = result.top_countries
    row.country_scores = result.country_scores
    row.llm_cost_usd = result.cost_usd
    await _record(session, row, "demo.completed", ip)
    await session.flush()
    return row


async def start_demo(
    session: AsyncSession,
    *,
    website_url: str,
    captcha_token: str | None,
    consent: bool,
    ip: str | None,
):
    if not consent:
        raise AppError("DEM-003", "Pernyataan kepemilikan wajib dicentang.", status_code=400)
    await verify_captcha(captcha_token, ip)
    assert_url_allowed(website_url)
    settings = get_settings()
    now = datetime.now(UTC)
    expires_at = now + timedelta(days=RETENTION_DAYS)
    domain = _domain(website_url)
    ip_hash = hash_ip(ip) or ""
    await demo_repo.delete_expired(session, now)
    cached = await demo_repo.find_cached(
        session, domain=domain, since=now - timedelta(days=settings.demo_cache_days)
    )
    if cached is not None:
        return await _copy_cached(
            session,
            cached,
            website_url=website_url,
            domain=domain,
            ip_hash=ip_hash,
            expires_at=expires_at,
        )
    # shortcut: count-then-insert is not atomic; add a lock if concurrent volume grows.
    await _check_limits(session, ip_hash=ip_hash, domain=domain, now=now)
    row = await demo_repo.create(
        session,
        website_url=website_url,
        domain=domain,
        ip_hash=ip_hash,
        expires_at=expires_at,
    )
    return await _run(session, row, ip)
