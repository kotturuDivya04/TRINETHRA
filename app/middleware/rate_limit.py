"""
In-memory rate-limiting middleware powered by **slowapi**.

Keyed by client IP address. The default limit is read from settings.
"""

from __future__ import annotations

from fastapi import FastAPI
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.config import Settings

# Module-level limiter so route decorators can reference it.
limiter = Limiter(key_func=get_remote_address)


def setup_rate_limiter(app: FastAPI, settings: Settings) -> None:
    """Attach the slowapi limiter and its error handler to the app."""
    limiter._default_limits = [f"{settings.rate_limit_per_minute}/minute"]
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
