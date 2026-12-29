"""Limits that stop one visitor, or one bad day, from using up the free AI quota."""

import time
from collections import Counter

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

HOUR = 60 * 60
DAY = 24 * HOUR

VISITOR_REQUESTS_PER_HOUR = 60
AI_CALLS_PER_DAY = 300
MAX_BODY_BYTES = 300_000


class Limiter:
    """Counts uses per key, and starts again from zero in each new time window."""

    def __init__(self, max_uses: int, window_seconds: int):
        self.max_uses = max_uses
        self.window_seconds = window_seconds
        self.reset()

    def reset(self) -> None:
        self.window = None
        self.uses = Counter()

    def allow(self, key: str) -> bool:
        window = int(time.time() // self.window_seconds)
        if window != self.window:
            self.window = window
            self.uses.clear()
        if self.uses[key] >= self.max_uses:
            return False
        self.uses[key] += 1
        return True


# The counts live in memory: they reset on restart and aren't shared between servers.
visitor_limiter = Limiter(VISITOR_REQUESTS_PER_HOUR, HOUR)
ai_limiter = Limiter(AI_CALLS_PER_DAY, DAY)


def get_visitor(request: Request) -> str:
    """The visitor's address, used to count their requests."""
    # Render is behind Cloudflare, which sets this header and refuses fake ones.
    # Visitors can fake X-Forwarded-For, so we don't use that.
    address = request.headers.get("cf-connecting-ip")
    if address:
        return address
    return request.client.host if request.client else "unknown"


def limit_visitor(request: Request) -> None:
    """Runs before each /api route and stops visitors who send too many requests."""
    if not visitor_limiter.allow(get_visitor(request)):
        raise HTTPException(429, "Too many requests. Please try again in an hour.")


async def limit_body_size(request: Request, call_next):
    """Refuse very large requests before reading them."""
    if request.method == "POST":
        size = request.headers.get("content-length", "")
        if not size.isdigit():
            return JSONResponse({"detail": "The request has no size."}, 411)
        if int(size) > MAX_BODY_BYTES:
            return JSONResponse({"detail": "The request is too large."}, 413)
    return await call_next(request)
