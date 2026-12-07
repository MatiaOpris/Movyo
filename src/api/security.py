"""Security middleware: Origin validation, Content-Type checks, body size limits, and rate limiting."""

from collections import defaultdict, deque
import os
import time
from typing import Deque, Dict, List, Optional
from urllib.parse import urlparse

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

_STATE_CHANGING_METHODS = {"POST", "PATCH", "PUT", "DELETE"}
_BODY_METHODS = {"POST", "PATCH", "PUT"}


def get_allowed_origins() -> List[str]:
    """Load explicit allowed CORS/Origin values from ALLOWED_ORIGINS env var."""
    raw = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
    origins = [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip() and origin.strip() != "*"]
    return origins or ["http://localhost:3000"]


class SlidingWindowRateLimiter:
    """In-memory per-IP sliding window rate limiter for abuse mitigation."""

    def __init__(self, max_requests: int = 120, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._buckets: Dict[str, Deque[float]] = defaultdict(deque)

    def check(self, client_ip: str) -> Optional[int]:
        """Return None if allowed, or retry_after seconds if rate limit exceeded."""
        now = time.monotonic()
        cutoff = now - self.window_seconds
        bucket = self._buckets[client_ip]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            retry_after = max(1, int(self.window_seconds - (now - bucket[0])))
            return retry_after
        bucket.append(now)
        return None

    def reset(self) -> None:
        self._buckets.clear()


class SecurityMiddleware(BaseHTTPMiddleware):
    """Applies body-size limits, Content-Type checks, Origin validation, rate limiting, and headers."""

    def __init__(
        self,
        app,
        allowed_origins: List[str],
        rate_limiter: SlidingWindowRateLimiter,
        max_body_bytes: int = 65_536,
        enforce_origin_on_write: bool = False,
    ) -> None:
        super().__init__(app)
        self._allowed_origins = {o.rstrip("/") for o in allowed_origins}
        self._rate_limiter = rate_limiter
        self._max_body_bytes = max_body_bytes
        self._enforce_origin_on_write = enforce_origin_on_write

    @staticmethod
    def _extract_origin_from_referer(referer: str) -> str:
        parsed = urlparse(referer)
        if parsed.scheme and parsed.netloc:
            return f"{parsed.scheme}://{parsed.netloc}".rstrip("/")
        return ""

    async def dispatch(self, request: Request, call_next):
        if request.url.path.startswith("/api/"):
            client_ip = request.client.host if request.client else "unknown"
            retry_after = self._rate_limiter.check(client_ip)
            if retry_after is not None:
                return JSONResponse(
                    status_code=429,
                    content={"detail": "Too many requests. Please slow down.", "code": "rate_limit_exceeded"},
                    headers={"Retry-After": str(retry_after)},
                )

            if request.method in _STATE_CHANGING_METHODS:
                origin = request.headers.get("origin")
                referer = request.headers.get("referer")
                if origin:
                    if origin.rstrip("/") not in self._allowed_origins:
                        return JSONResponse(
                            status_code=403,
                            content={"detail": "Origin not allowed.", "code": "forbidden_origin"},
                        )
                elif referer:
                    ref_origin = self._extract_origin_from_referer(referer)
                    if ref_origin not in self._allowed_origins:
                        return JSONResponse(
                            status_code=403,
                            content={"detail": "Referer origin not allowed.", "code": "forbidden_origin"},
                        )
                elif self._enforce_origin_on_write:
                    return JSONResponse(
                        status_code=403,
                        content={"detail": "Missing Origin header.", "code": "missing_origin"},
                    )

            if request.method in _BODY_METHODS:
                content_type = request.headers.get("content-type", "").split(";")[0].strip().lower()
                if content_type != "application/json":
                    return JSONResponse(
                        status_code=400,
                        content={
                            "detail": "Content-Type must be application/json.",
                            "code": "invalid_content_type",
                        },
                    )
                content_length = request.headers.get("content-length")
                if content_length and content_length.isdigit() and int(content_length) > self._max_body_bytes:
                    return JSONResponse(
                        status_code=400,
                        content={"detail": "Request body exceeds size limit.", "code": "payload_too_large"},
                    )
                body = await request.body()
                if len(body) > self._max_body_bytes:
                    return JSONResponse(
                        status_code=400,
                        content={"detail": "Request body exceeds size limit.", "code": "payload_too_large"},
                    )

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if request.url.path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response
