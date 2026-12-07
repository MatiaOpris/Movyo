"""Security middleware: Origin validation, Content-Type checks, body size limits, and rate limiting."""

from collections import defaultdict, deque
import os
import time
from typing import Deque, Dict, List, Optional
from urllib.parse import urlparse

from fastapi.responses import JSONResponse
from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

_STATE_CHANGING_METHODS = {"POST", "PATCH", "PUT", "DELETE"}
_BODY_METHODS = {"POST", "PATCH", "PUT"}


_DEFAULT_DEV_ORIGINS = [
    f"http://{host}:{port}"
    for port in range(3000, 3006)
    for host in ("localhost", "127.0.0.1")
]


def get_allowed_origins() -> List[str]:
    """Load explicit allowed CORS/Origin values from ALLOWED_ORIGINS env var."""
    raw = os.getenv("ALLOWED_ORIGINS", "").strip()
    if not raw:
        return list(_DEFAULT_DEV_ORIGINS)
    origins = [
        origin.strip().rstrip("/")
        for origin in raw.split(",")
        if origin.strip() and origin.strip() != "*"
    ]
    return origins or list(_DEFAULT_DEV_ORIGINS)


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


class _PayloadTooLargeError(Exception):
    """Internal signal raised when streamed request body exceeds max_body_bytes."""


class SecurityMiddleware:
    """Pure ASGI middleware applying body-size limits, Content-Type checks, Origin validation, rate limiting, and headers."""

    def __init__(
        self,
        app: ASGIApp,
        allowed_origins: List[str],
        rate_limiter: SlidingWindowRateLimiter,
        max_body_bytes: int = 65_536,
        enforce_origin_on_write: bool = False,
    ) -> None:
        self.app = app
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

    @staticmethod
    def _apply_security_headers(headers: List[tuple[bytes, bytes]], is_api: bool) -> None:
        extra = [
            (b"x-content-type-options", b"nosniff"),
            (b"x-frame-options", b"DENY"),
            (b"referrer-policy", b"strict-origin-when-cross-origin"),
        ]
        if is_api:
            extra.append((b"cache-control", b"no-store"))
        existing = {k.lower() for k, _ in headers}
        for k, v in extra:
            if k not in existing:
                headers.append((k, v))

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path: str = scope.get("path", "")
        method: str = scope.get("method", "GET").upper()
        is_api = path.startswith("/api/")
        headers = Headers(scope=scope)

        if is_api:
            client = scope.get("client")
            client_ip = client[0] if client else "unknown"
            retry_after = self._rate_limiter.check(client_ip)
            if retry_after is not None:
                resp = JSONResponse(
                    status_code=429,
                    content={"detail": "Too many requests. Please slow down.", "code": "rate_limit_exceeded"},
                    headers={"Retry-After": str(retry_after)},
                )
                await resp(scope, receive, send)
                return

            if method in _STATE_CHANGING_METHODS:
                origin = headers.get("origin")
                referer = headers.get("referer")
                if origin:
                    if origin.rstrip("/") not in self._allowed_origins:
                        resp = JSONResponse(
                            status_code=403,
                            content={"detail": "Origin not allowed.", "code": "forbidden_origin"},
                        )
                        await resp(scope, receive, send)
                        return
                elif referer:
                    ref_origin = self._extract_origin_from_referer(referer)
                    if ref_origin not in self._allowed_origins:
                        resp = JSONResponse(
                            status_code=403,
                            content={"detail": "Referer origin not allowed.", "code": "forbidden_origin"},
                        )
                        await resp(scope, receive, send)
                        return
                elif self._enforce_origin_on_write:
                    resp = JSONResponse(
                        status_code=403,
                        content={"detail": "Missing Origin header.", "code": "missing_origin"},
                    )
                    await resp(scope, receive, send)
                    return

            if method in _BODY_METHODS:
                content_type = headers.get("content-type", "").split(";")[0].strip().lower()
                if content_type != "application/json":
                    resp = JSONResponse(
                        status_code=400,
                        content={
                            "detail": "Content-Type must be application/json.",
                            "code": "invalid_content_type",
                        },
                    )
                    await resp(scope, receive, send)
                    return

                content_length = headers.get("content-length")
                if content_length and content_length.isdigit() and int(content_length) > self._max_body_bytes:
                    resp = JSONResponse(
                        status_code=400,
                        content={"detail": "Request body exceeds size limit.", "code": "payload_too_large"},
                    )
                    await resp(scope, receive, send)
                    return

        received_bytes = 0
        max_bytes = self._max_body_bytes

        async def limited_receive() -> Message:
            nonlocal received_bytes
            message = await receive()
            if message["type"] == "http.request" and is_api and method in _BODY_METHODS:
                received_bytes += len(message.get("body", b""))
                if received_bytes > max_bytes:
                    raise _PayloadTooLargeError()
            return message

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                raw_headers = list(message.get("headers", []))
                self._apply_security_headers(raw_headers, is_api)
                message["headers"] = raw_headers
            await send(message)

        try:
            await self.app(scope, limited_receive, send_with_headers)
        except _PayloadTooLargeError:
            resp = JSONResponse(
                status_code=400,
                content={"detail": "Request body exceeds size limit.", "code": "payload_too_large"},
            )
            await resp(scope, receive, send)
