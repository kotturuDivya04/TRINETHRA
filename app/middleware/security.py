"""
Security middleware — CORS configuration and HTTP security headers.
"""

from __future__ import annotations

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from starlette.datastructures import Headers, MutableHeaders
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.types import Message, Receive, Scope, Send

from app.config import Settings


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Inject browser-side security headers into non-OPTIONS responses."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        # Preflight requests should pass straight to CORS handler
        if request.method == "OPTIONS":
            return await call_next(request)

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        return response


class CustomCORSMiddleware(CORSMiddleware):
    """
    Subclass of Starlette CORSMiddleware that only injects CORS headers
    (including Access-Control-Allow-Credentials and Access-Control-Expose-Headers)
    when the request origin is actually an allowed origin.

    When the request origin is NOT handled by this middleware (e.g. production
    origins handled upstream by Zoho Catalyst Gateway), it passes the response
    through completely untouched so that the gateway's headers are never duplicated.
    """

    async def send(self, message: Message, send: Send, request_headers: Headers) -> None:
        if message["type"] != "http.response.start":
            await send(message)
            return

        origin = request_headers.get("Origin") or request_headers.get("origin")
        if not origin or not self.is_allowed_origin(origin=origin):
            # Not an allowed origin for this middleware — do not inject any CORS headers
            await send(message)
            return

        message.setdefault("headers", [])
        headers = MutableHeaders(scope=message)
        headers.update(self.simple_headers)
        has_cookie = "cookie" in request_headers

        if self.allow_all_origins and has_cookie:
            self.allow_explicit_origin(headers, origin)
        elif not self.allow_all_origins and self.is_allowed_origin(origin=origin):
            self.allow_explicit_origin(headers, origin)

        await send(message)


def setup_security(app: FastAPI, settings: Settings) -> None:
    """Register CORS and security-header middleware on the application."""

    # Note: Middleware added FIRST executes LAST in Starlette/FastAPI onion model.
    # SecurityHeadersMiddleware is added first so CORSMiddleware wraps it,
    # ensuring CORSMiddleware processes preflight OPTIONS before other middlewares.
    app.add_middleware(SecurityHeadersMiddleware)

    app.add_middleware(
        CustomCORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
        allow_headers=["Content-Type", "Authorization", "X-Requested-With", "Accept", "Origin", "*"],
        expose_headers=["X-Request-Id"],
    )
