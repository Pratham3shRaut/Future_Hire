"""FastAPI application factory.

Wires middleware, exception handlers, observability, and the versioned API
router. Health/readiness probes live at the root for load balancers.
"""

from __future__ import annotations

from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from prometheus_fastapi_instrumentator import Instrumentator

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import configure_logging
from app.core.middleware import RequestContextMiddleware, SecurityHeadersMiddleware
from app.core.redis import redis_client

logger = structlog.get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    logger.info("app_starting", env=settings.ENVIRONMENT, version="0.1.0")
    try:
        await redis_client.ping()
        logger.info("redis_connected")
    except Exception:  # non-fatal in local dev
        logger.warning("redis_unavailable")
    yield
    await redis_client.aclose()
    logger.info("app_stopped")


def create_app() -> FastAPI:
    configure_logging()
    app = FastAPI(
        title=settings.APP_NAME,
        version="0.1.0",
        description="FutureHire AI — AI Career Operating System API",
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    # ---- middleware (order matters: last added runs first) ----
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestContextMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Request-ID"],
    )

    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.API_V1_PREFIX)

    # ---- observability ----
    Instrumentator().instrument(app).expose(app, endpoint="/metrics", include_in_schema=False)

    # ---- probes ----
    @app.get("/health", tags=["System"], include_in_schema=False)
    async def health() -> dict[str, str]:
        return {"status": "ok", "service": settings.APP_NAME}

    @app.get("/ready", tags=["System"], include_in_schema=False)
    async def ready() -> dict[str, str]:
        await redis_client.ping()
        return {"status": "ready"}

    return app


app = create_app()
