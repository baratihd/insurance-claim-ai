"""FastAPI application factory and production composition root."""

from __future__ import annotations

import logging
import time
from collections.abc import AsyncIterator, Awaitable, Callable, Mapping
from contextlib import asynccontextmanager
from uuid import uuid4

import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from prometheus_client import Counter, Histogram, make_asgi_app
from redis.asyncio import Redis
from sqlalchemy import text
from starlette.responses import Response

from claims_ai.api.dependencies import AppContainer
from claims_ai.api.routes import router
from claims_ai.apps.services import AnalysisApplicationService
from claims_ai.core.errors import (
    ClaimsAIError,
    IdempotencyConflict,
    PermissionDenied,
    ResourceNotFound,
    UnsupportedDocument,
)
from claims_ai.infra.auth import OIDCTokenVerifier
from claims_ai.infra.db.uow import SQLAlchemyUnitOfWorkFactory
from claims_ai.infra.logging import configure_logging
from claims_ai.infra.object_store import MinioObjectStore
from claims_ai.infra.observability import configure_tracing
from claims_ai.infra.settings import Settings, get_settings

logger = logging.getLogger(__name__)
REQUEST_COUNT = Counter(
    "claims_ai_http_requests_total", "HTTP requests", ("method", "route", "status")
)
REQUEST_DURATION = Histogram(
    "claims_ai_http_request_duration_seconds", "HTTP request duration", ("method", "route")
)


def build_container(settings: Settings) -> AppContainer:
    uow_factory = SQLAlchemyUnitOfWorkFactory(settings.database_url)
    object_store = MinioObjectStore(
        endpoint=settings.minio_endpoint,
        access_key=settings.minio_access_key.get_secret_value(),
        secret_key=settings.minio_secret_key.get_secret_value(),
        secure=settings.minio_secure,
        bucket=settings.minio_bucket,
    )
    verifier = OIDCTokenVerifier(
        issuer=settings.oidc_issuer,
        audience=settings.oidc_audience,
        algorithms=settings.oidc_algorithms,
    )
    service = AnalysisApplicationService(
        uow_factory=uow_factory,
        object_store=object_store,
        maximum_upload_bytes=settings.maximum_upload_bytes,
        upload_expiry_seconds=settings.upload_expiry_seconds,
    )
    return AppContainer(
        settings=settings,
        service=service,
        token_verifier=verifier,
        uow_factory=uow_factory,
        object_store=object_store,
        redis=Redis.from_url(settings.redis_url, decode_responses=True),
    )


def create_app(container: AppContainer | None = None) -> FastAPI:
    settings = container.settings if container else get_settings()
    configure_logging(settings.log_level)
    configure_tracing(settings.otel_endpoint, settings.environment)

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        owns_container = container is None
        application.state.container = container or build_container(settings)
        logger.info({"event": "application.started", "environment": settings.environment})
        try:
            yield
        finally:
            if owns_container:
                active: AppContainer = application.state.container
                if active.redis is not None:
                    await active.redis.aclose()
                if active.uow_factory is not None:
                    await active.uow_factory.dispose()
            logger.info({"event": "application.stopped"})

    application = FastAPI(
        title="Insurance Claims AI",
        version="0.1.0",
        description=(
            "Tenant-scoped health document analysis sidecar. COMPLETE is not claim approval."
        ),
        lifespan=lifespan,
    )
    application.include_router(router)
    application.mount("/metrics", make_asgi_app())
    _install_middleware(application)
    _install_exception_handlers(application)
    FastAPIInstrumentor.instrument_app(application, excluded_urls="/health/live,/metrics")

    @application.get("/health/live", include_in_schema=False)
    async def liveness() -> dict[str, str]:
        return {"status": "live"}

    @application.get("/health/ready", include_in_schema=False)
    async def readiness(request: Request) -> JSONResponse:
        active: AppContainer = request.app.state.container
        checks: dict[str, bool] = {}
        if active.uow_factory is not None:
            try:
                async with active.uow_factory.engine.connect() as connection:
                    await connection.execute(text("SELECT 1"))
                checks["postgres"] = True
            except Exception:
                checks["postgres"] = False
        if active.object_store is not None:
            checks["object_store"] = await active.object_store.is_ready()
        if active.redis is not None:
            try:
                checks["redis"] = bool(await active.redis.ping())
            except Exception:
                checks["redis"] = False
        ready = all(checks.values()) if checks else True
        return JSONResponse(
            status_code=200 if ready else 503,
            content={"status": "ready" if ready else "not_ready", "checks": checks},
        )

    return application


def _install_middleware(application: FastAPI) -> None:
    @application.middleware("http")
    async def request_context(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request_id = str(uuid4())
        request.state.trace_id = request_id
        started = time.perf_counter()
        response = await call_next(request)
        route = request.scope.get("route")
        route_path = getattr(route, "path", "unmatched")
        elapsed = time.perf_counter() - started
        REQUEST_COUNT.labels(request.method, route_path, str(response.status_code)).inc()
        REQUEST_DURATION.labels(request.method, route_path).observe(elapsed)
        response.headers["X-Request-ID"] = request_id
        return response


def _install_exception_handlers(application: FastAPI) -> None:
    @application.exception_handler(ClaimsAIError)
    async def claims_error(request: Request, exc: ClaimsAIError) -> JSONResponse:
        status_code = 400
        if isinstance(exc, ResourceNotFound):
            status_code = 404
        elif isinstance(exc, IdempotencyConflict):
            status_code = 409
        elif isinstance(exc, PermissionDenied):
            status_code = 403
        elif isinstance(exc, UnsupportedDocument):
            status_code = 415
        return _error(request, status_code, exc.code, str(exc))

    @application.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        details = {
            "violations": [
                {"location": [str(part) for part in item["loc"]], "type": item["type"]}
                for item in exc.errors()
            ]
        }
        return _error(
            request, 422, "REQUEST_VALIDATION_FAILED", "Request validation failed", details
        )

    @application.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        return _error(request, exc.status_code, "HTTP_ERROR", str(exc.detail))

    @application.exception_handler(Exception)
    async def unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            {"event": "request.failed", "trace_id": getattr(request.state, "trace_id", "unknown")},
            exc_info=exc,
        )
        return _error(request, 500, "INTERNAL_ERROR", "An unexpected error occurred")


def _error(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details: Mapping[str, object] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details or {},
                "trace_id": getattr(request.state, "trace_id", "unknown"),
            }
        },
    )


app = create_app()


def run() -> None:
    uvicorn.run("claims_ai.api.main:app", host="0.0.0.0", port=8000)  # noqa: S104
