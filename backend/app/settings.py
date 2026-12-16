"""Runtime configuration. The environment is fixed by the deployment (docs/06:133)."""

import re
from pathlib import Path
from typing import Literal

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[2]
# An exact origin: scheme + host [+ port], no path, no wildcard (docs/14:157).
_ORIGIN = re.compile(r"^https?://[A-Za-z0-9.-]+(:[0-9]{1,5})?$")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="QUIPU_", extra="ignore")

    env: Literal["demo", "pilot", "prod"] = "demo"
    admin_key: SecretStr | None = None
    data_dir: Path = REPO_ROOT / "data"
    db_path: Path = REPO_ROOT / "backend" / "var" / "quipu.sqlite3"
    database_url: SecretStr | None = None
    snapshot_dir: Path = REPO_ROOT / "data" / "snapshots"
    app_version: str = "0.1.0"
    catalog_version: str = "2026.12.15"
    # Contact address sent to CrossRef `mailto=` and in the Wikimedia User-Agent (polite-pool rules).
    contact_email: str = ""
    # Browser origins allowed by CORS: the environment's Vercel origin (set in deployment) and
    # localhost during development. CORS never authorizes operations (docs/14:157).
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:4173"]

    @field_validator("cors_origins")
    @classmethod
    def _exact_origins_only(cls, origins: list[str]) -> list[str]:
        for origin in origins:
            if not _ORIGIN.fullmatch(origin):
                raise ValueError("cors_origins must be exact origins without wildcards or paths")
        return origins
