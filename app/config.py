"""
Application configuration loaded from environment variables via Pydantic Settings.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralised application settings – populated from `.env` at startup."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Zoho Catalyst ────────────────────────────────────────────────────
    catalyst_project_id: str = ""
    catalyst_project_key: str = ""
    catalyst_project_domain: str = ""
    catalyst_environment: str = "Development"
    catalyst_folder_id: str = ""
    catalyst_auth_token: str = ""

    # ── Chatbot / Zoho QuickML RAG Integration ────────────────────────────
    chatbot_api_url: str = ""
    chatbot_timeout: int = 15
    quickml_endpoint_url: str = ""
    quickml_endpoint_key: str = ""
    quickml_org_id: str = ""
    quickml_client_id: str = ""
    quickml_client_secret: str = ""
    quickml_refresh_token: str = ""
    quickml_token_url: str = "https://accounts.zoho.in/oauth/v2/token"

    # ── JWT / Security ───────────────────────────────────────────────────
    jwt_secret_key: str = "change-this-to-a-strong-random-secret"
    jwt_algorithm: str = "HS256"
    jwt_expiry_minutes: int = 480
    allowed_origins: str = "http://localhost:3000,http://127.0.0.1:3000,http://localhost:5173,http://127.0.0.1:5173"
    rate_limit_per_minute: int = 60

    # ── Application ──────────────────────────────────────────────────────
    app_env: str = "production"
    log_level: str = "INFO"
    api_prefix: str = "/api/v1"

    # ── Derived helpers ──────────────────────────────────────────────────
    @property
    def allowed_origins_list(self) -> list[str]:
        """Parse the comma-separated ALLOWED_ORIGINS string into a list."""
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        """Check if environment is set to production."""
        return self.app_env.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings singleton."""
    return Settings()
