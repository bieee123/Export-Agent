from __future__ import annotations

import asyncio
from datetime import UTC, datetime

from app.core.db.session import SessionLocal
from app.core.logging.logger import get_logger
from app.modules.demo.repo import demo_repo

logger = get_logger(__name__)
INTERVAL_SECONDS = 3600


async def cleanup_expired() -> int:
    async with SessionLocal() as session:
        async with session.begin():
            return await demo_repo.delete_expired(session, datetime.now(UTC))


async def cleanup_loop() -> None:
    while True:
        try:
            await cleanup_expired()
        except Exception:
            logger.exception("demo retention cleanup failed")
        await asyncio.sleep(INTERVAL_SECONDS)
