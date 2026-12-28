"""
TRINETHRA FastAPI Application Entry Point.
Configures middleware, exception handlers, JSON logging, and registers all routes.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from fastapi import FastAPI, APIRouter

from app.config import get_settings
from app.exceptions.handler import register_exception_handlers
from app.logging.config import setup_logging, get_logger
from app.middleware.rate_limit import setup_rate_limiter
from app.middleware.security import setup_security

# Route imports
from app.routes import (
    health,
    auth,
    dashboard,
    cases,
    victims,
    accused,
    complainants,
    employees,
    crime,
    chatbot,
    network,
    reports,
    search,
    hotspots,
    files,
)

logger = get_logger("app.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle events for FastAPI startup and shutdown."""
    logger.info("Starting up TRINETHRA FastAPI Backend application...")
    yield
    logger.info("Shutting down TRINETHRA FastAPI Backend application...")


def create_app() -> FastAPI:
    """Factory function to build and configure the FastAPI application instance."""
    settings = get_settings()

    # Initialize logging
    setup_logging(settings.log_level)

    app = FastAPI(
        title="TRINETHRA API",
        description="Intelligent AI Investigation Platform Backend API for Karnataka State Police.",
        version="1.0.0",
        lifespan=lifespan,
    )

    # 1. Setup Security & CORS Middleware
    setup_security(app, settings)

    # 2. Setup SlowAPI Rate Limiter
    setup_rate_limiter(app, settings)

    # 3. Register Centralized Exception Handlers
    register_exception_handlers(app)

    # 4. Include Routers
    # Root metadata endpoint
    @app.get("/")
    async def root_endpoint():
        return {
            "title": "TRINETHRA API",
            "description": "Intelligent AI Investigation Platform Backend API for Karnataka State Police.",
            "version": "1.0.0",
            "docs_url": "/docs",
            "status": "RUNNING"
        }

    # Health checks are exposed outside of standard API version prefix
    app.include_router(health.router)

    # Directly support /api/chat/ask as well as /api/v1/chat/ask
    direct_chat_router = APIRouter(prefix="/api")
    direct_chat_router.include_router(chatbot.router)
    app.include_router(direct_chat_router)

    # Group all domain route handlers under version prefix /api/v1
    api_router = APIRouter(prefix=settings.api_prefix)
    api_router.include_router(health.router)
    api_router.include_router(auth.router)
    api_router.include_router(dashboard.router)
    api_router.include_router(cases.router)
    api_router.include_router(victims.router)
    api_router.include_router(accused.router)
    api_router.include_router(complainants.router)
    api_router.include_router(employees.router)
    api_router.include_router(crime.router)
    api_router.include_router(chatbot.router)
    api_router.include_router(chatbot.legacy_router)
    api_router.include_router(network.router)
    api_router.include_router(reports.router)
    api_router.include_router(search.router)
    api_router.include_router(hotspots.router)
    api_router.include_router(files.router)

    app.include_router(api_router)

    return app


app = create_app()
