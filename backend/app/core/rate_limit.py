"""Lightweight in-memory sliding-window rate limiter for prototype API protection."""

from collections import defaultdict, deque
import time
from fastapi import HTTPException, Request, status

from app.core.config import RATE_LIMIT_ENABLED

_REQUEST_LOG: dict[str, deque[float]] = defaultdict(deque)


def rate_limit(bucket: str, max_requests: int = 30, window_seconds: int = 60):
    """FastAPI dependency enforcing per-IP sliding-window rate limits."""

    def _checker(request: Request) -> None:
        if not RATE_LIMIT_ENABLED:
            return
        client_ip = request.client.host if request.client else "unknown"
        key = f"{bucket}:{client_ip}"
        now = time.monotonic()
        q = _REQUEST_LOG[key]
        while q and (now - q[0]) > window_seconds:
            q.popleft()
        if len(q) >= max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please wait before retrying.",
            )
        q.append(now)

    return _checker


def clear_rate_limits() -> None:
    """Helper for test isolation."""
    _REQUEST_LOG.clear()
