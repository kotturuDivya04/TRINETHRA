"""
Thin wrapper around the Zoho Catalyst SDK.

On **AppSail** the SDK auto-initialises from the runtime environment headers.
For **local development** we wrap requests with project credentials and OAuth token.
"""

from __future__ import annotations

import os

# Ensure Catalyst SDK points to India DC endpoints BEFORE importing zcatalyst_sdk
os.environ.setdefault("X_ZOHO_CATALYST_CONSOLE_URL", "https://api.catalyst.zoho.in")
os.environ.setdefault("X_ZOHO_CATALYST_ACCOUNTS_URL", "https://accounts.zoho.in")

import zcatalyst_sdk
import zcatalyst_sdk._constants as _sdk_constants

# Guarantee the constant is correct even if zcatalyst_sdk was imported earlier
_sdk_constants.APP_DOMAIN = os.environ.get("X_ZOHO_CATALYST_CONSOLE_URL", "https://api.catalyst.zoho.in")
_sdk_constants.ACCOUNTS_URL = os.environ.get("X_ZOHO_CATALYST_ACCOUNTS_URL", "https://accounts.zoho.in")

from functools import lru_cache
from typing import Any

from app.config import Settings, get_settings
from app.logging.config import get_logger

logger = get_logger(__name__)


def _read_live_cli_token() -> str:
    """Read latest access token from Catalyst CLI configuration if available."""
    try:
        import subprocess
        cmd = [
            "node",
            "-e",
            "const Credential = require('C:/Users/Dell/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/authentication/credential.js').default; "
            "const cs = require('C:/Users/Dell/AppData/Roaming/npm/node_modules/zcatalyst-cli/lib/util_modules/config-store.js').default; "
            "const enc = cs.get('in.credential'); "
            "const dec = Credential.crypt.decrypt(enc); "
            "console.log(dec.access_token);"
        ]
        out = subprocess.check_output(cmd, text=True, timeout=5).strip()
        if out and out.startswith("1000."):
            return out
    except Exception:
        pass
    return ""


class _CatalystRequestWrapper:
    """Wraps a FastAPI Request or standalone call with required Catalyst headers."""

    def __init__(self, orig_req: Any, default_headers: dict[str, str]) -> None:
        self._orig = orig_req
        headers: dict[str, str] = {}
        if orig_req is not None and hasattr(orig_req, "headers") and orig_req.headers:
            headers = dict(orig_req.headers)
        for k, v in default_headers.items():
            if k not in headers and v:
                headers[k] = str(v)
        self.headers = headers

    def __getattr__(self, item: str) -> Any:
        if self._orig is not None:
            return getattr(self._orig, item)
        raise AttributeError(item)


class CatalystClient:
    """Gateway to every low-level Catalyst resource (Data Store, File Store, ZCQL)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def _build_default_headers(self) -> dict[str, str]:
        token = _read_live_cli_token() or self._settings.catalyst_auth_token or os.environ.get("CATALYST_AUTH_TOKEN", "")
        project_id = self._settings.catalyst_project_id or "43979000000040001"
        project_key = self._settings.catalyst_project_key or project_id
        project_domain = self._settings.catalyst_project_domain or "50044179681"
        environment = self._settings.catalyst_environment or "Development"

        return {
            "X-ZC-ProjectId": project_id,
            "X-ZC-Project-Key": project_key,
            "X-ZC-Project-Domain": project_domain,
            "X-ZC-Environment": environment,
            "X-ZC-Admin-Cred-Token": token,
            "X-ZC-Admin-Cred-Type": "token",
            "X-ZC-User-Type": "admin",
            "X-ZC-User-Cred-Token": token,
            "X-ZC-User-Cred-Type": "token",
        }

    def get_app(self, request: Any = None) -> Any:
        """Get or initialize the Catalyst SDK application handle."""
        try:
            # Check if incoming request already has Catalyst AppSail headers
            has_appsail_headers = False
            if request is not None and hasattr(request, "headers") and request.headers:
                req_h = {k.lower(): v for k, v in dict(request.headers).items()}
                if "x-zc-projectid" in req_h or "x-zc-project-id" in req_h:
                    has_appsail_headers = True

            if has_appsail_headers:
                app = zcatalyst_sdk.initialize(req=request)
                logger.debug("Catalyst SDK initialized with AppSail request context")
                return app

            # Local dev / test environment: wrap request with credentials
            defaults = self._build_default_headers()
            req_wrapper = _CatalystRequestWrapper(request, defaults)
            app = zcatalyst_sdk.initialize(req=req_wrapper)
            logger.debug("Catalyst SDK initialized with credential wrapper")
            return app

        except Exception as exc:
            logger.error("Failed to initialise Catalyst SDK: %s", exc)
            raise

    # ── Resource accessors ──────────────────────────────────────────────────
    def get_datastore(self, request: Any = None) -> Any:
        """Return a DataStore service instance."""
        return self.get_app(request).datastore()

    def get_filestore(self, request: Any = None) -> Any:
        """Return a FileStore service instance."""
        return self.get_app(request).filestore()

    def get_zcql(self, request: Any = None) -> Any:
        """Return a ZCQL service instance."""
        return self.get_app(request).zcql()


@lru_cache
def get_catalyst_client() -> CatalystClient:
    """Return a cached CatalystClient singleton."""
    return CatalystClient(get_settings())
