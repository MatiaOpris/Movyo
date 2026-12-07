"""FastAPI application factory, CORS, security middleware, and exception handlers."""

from contextlib import asynccontextmanager
import logging
import os
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.api.dependencies import container
from src.api.routes.movies import router as movies_router
from src.api.security import (
    SecurityMiddleware,
    SlidingWindowRateLimiter,
    get_allowed_origins,
)
from src.domain.exceptions import (
    DuplicateIdError,
    EntityNotFoundError,
    RepositoryError,
    ValidationError,
)
from src.services.movie_rental_service import MovieRentalService

load_dotenv()
logger = logging.getLogger("movyo.api")


def create_app(
    movie_service: Optional[MovieRentalService] = None,
    rate_limiter: Optional[SlidingWindowRateLimiter] = None,
    enforce_origin_on_write: Optional[bool] = None,
) -> FastAPI:
    """Create and configure the Movyo FastAPI application."""
    limiter = rate_limiter or SlidingWindowRateLimiter(
        max_requests=int(os.getenv("RATE_LIMIT_REQUESTS", "120")),
        window_seconds=int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60")),
    )
    allowed_origins = get_allowed_origins()
    enforce_origin = (
        enforce_origin_on_write
        if enforce_origin_on_write is not None
        else os.getenv("ENFORCE_ORIGIN_CHECK", "false").lower() == "true"
    )

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        container.initialize(movie_service=movie_service)
        yield
        container.shutdown()

    application = FastAPI(
        title="Movyo Movie Catalog API",
        description="REST API for the Movyo movie catalog built on the existing Movyo Python backend.",
        version="1.0.0",
        lifespan=lifespan,
    )

    application.add_middleware(
        SecurityMiddleware,
        allowed_origins=allowed_origins,
        rate_limiter=limiter,
        max_body_bytes=int(os.getenv("MAX_REQUEST_BODY_BYTES", "65536")),
        enforce_origin_on_write=enforce_origin,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    @application.exception_handler(EntityNotFoundError)
    async def handle_not_found(_request: Request, exc: EntityNotFoundError):
        return JSONResponse(status_code=404, content={"detail": str(exc), "code": "not_found"})

    @application.exception_handler(DuplicateIdError)
    async def handle_duplicate(_request: Request, exc: DuplicateIdError):
        return JSONResponse(status_code=400, content={"detail": str(exc), "code": "duplicate_id"})

    @application.exception_handler(ValidationError)
    async def handle_domain_validation(_request: Request, exc: ValidationError):
        return JSONResponse(status_code=422, content={"detail": str(exc), "code": "validation_error"})

    @application.exception_handler(RequestValidationError)
    async def handle_request_validation(_request: Request, exc: RequestValidationError):
        messages = []
        for err in exc.errors():
            loc = ".".join(str(part) for part in err.get("loc", []) if part != "body")
            msg = err.get("msg", "Invalid value")
            messages.append(f"{loc}: {msg}" if loc else msg)
        return JSONResponse(
            status_code=422,
            content={"detail": "; ".join(messages) or "Invalid request payload.", "code": "validation_error"},
        )

    @application.exception_handler(RepositoryError)
    async def handle_repository_error(_request: Request, exc: RepositoryError):
        logger.error("Repository error: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "A storage error occurred.", "code": "storage_error"},
        )

    @application.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception):
        logger.exception("Unhandled error: %s", exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "An unexpected internal error occurred.", "code": "internal_error"},
        )

    @application.get("/api/health", tags=["Health"], summary="Health check")
    def health_check():
        return {"status": "ok", "backend": container.backend_name}

    application.include_router(movies_router)
    return application


app = create_app()
