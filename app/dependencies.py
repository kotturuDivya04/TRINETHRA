"""
FastAPI dependency-injection providers.

All route handlers use these via ``Depends(...)`` instead of constructing
services or reading settings directly.
"""

from __future__ import annotations

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.catalyst_client import get_catalyst_client
from app.config import Settings, get_settings
from app.exceptions.handler import UnauthorizedException
from app.logging.config import get_logger
from app.services.catalyst_service import CatalystService

logger = get_logger(__name__)

_bearer_scheme = HTTPBearer(auto_error=False)

DEV_OFFICER_USER = {
    "user_id": "372",
    "email": "officer@ksp.gov.in",
    "role": "officer"
}


# ── Settings ─────────────────────────────────────────────────────────────

def get_app_settings() -> Settings:
    """Provide the application settings singleton."""
    return get_settings()


# ── Catalyst service ─────────────────────────────────────────────────────

def get_catalyst_service(request: Request) -> CatalystService:
    """Provide a ready-to-use CatalystService instance."""
    client = get_catalyst_client()
    return CatalystService(client, request)


# ── Authentication ───────────────────────────────────────────────────────

async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    settings: Settings = Depends(get_app_settings),
) -> dict:
    """
    Decode and validate the JWT from the ``Authorization: Bearer <token>`` header.
    
    DEVELOPMENT OVERRIDE:
    Authentication is temporarily relaxed so development / audit APIs can be
    accessed without returning 401. If a valid token is supplied, it is decoded;
    otherwise a default officer context is returned.
    """
    if credentials is None:
        logger.debug("No Bearer token provided; defaulting to dev officer context")
        return DEV_OFFICER_USER

    token = credentials.credentials
    if not token or token in ("undefined", "null"):
        return DEV_OFFICER_USER

    try:
        from jose import JWTError, jwt

        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        user_id: str | None = payload.get("user_id")
        email: str | None = payload.get("email")
        role: str | None = payload.get("role")

        return {
            "user_id": user_id or "372",
            "email": email or "officer@ksp.gov.in",
            "role": role or "officer",
        }
    except Exception:
        # Development fallback: if token is expired/invalid, do not block the development API
        logger.debug("Token validation failed; falling back to dev officer context")
        return DEV_OFFICER_USER
