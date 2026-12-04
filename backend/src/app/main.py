from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request

from app.config.settings import get_settings
from app.core.errors.handlers import register_error_handlers
from app.core.logging.correlation import set_correlation_id
from app.modules.ai_ops.api.router import router as ai_ops_router
from app.modules.demo.api.public_router import router as demo_public_router
from app.modules.demo.api.seller_router import router as demo_seller_router
from app.modules.demo.service.cleanup_demo import cleanup_loop
from app.modules.identity.api.internal_router import router as internal_router
from app.modules.identity.api.router import router as identity_router
from app.modules.markets.api.router import data_router as market_data_router
from app.modules.markets.api.router import router as markets_router
from app.modules.operator.api.eval_router import eval_router
from app.modules.operator.api.router import router as operator_router
from app.modules.products.api.fields_router import fields_router
from app.modules.products.api.router import router as products_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    task = asyncio.create_task(cleanup_loop())
    try:
        yield
    finally:
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)


settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    docs_url=None if settings.environment == "prod" else "/docs",
    redoc_url=None if settings.environment == "prod" else "/redoc",
    lifespan=lifespan,
)
register_error_handlers(app)


@app.middleware("http")
async def correlation_middleware(request: Request, call_next):
    incoming = request.headers.get("x-correlation-id")
    correlation_id = incoming or str(uuid4())
    set_correlation_id(correlation_id)
    response = await call_next(request)
    response.headers["X-Correlation-ID"] = correlation_id
    return response


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(identity_router, prefix="/api/v1")
app.include_router(internal_router, prefix="/api/v1")
app.include_router(demo_public_router, prefix="/api/v1")
app.include_router(demo_seller_router, prefix="/api/v1")
app.include_router(ai_ops_router, prefix="/api/v1")
app.include_router(operator_router, prefix="/api/v1")
app.include_router(eval_router, prefix="/api/v1")
app.include_router(markets_router, prefix="/api/v1")
app.include_router(market_data_router, prefix="/api/v1")
app.include_router(products_router, prefix="/api/v1")
app.include_router(fields_router, prefix="/api/v1")
