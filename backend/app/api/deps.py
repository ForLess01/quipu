"""Shared request dependencies and the privacy-preserving validation error handler."""

import hmac
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from app.db.sqlite import SerializedConnection
from app.mlops.registry import ReleaseRegistry
from app.settings import Settings


class StrictModel(BaseModel):
    """Request bodies reject unknown fields (docs/06:158, T-SEC-03)."""

    model_config = ConfigDict(extra="forbid")


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_db(request: Request) -> SerializedConnection:
    return request.app.state.db


def get_registry(request: Request) -> ReleaseRegistry:
    return request.app.state.registry


SettingsDep = Annotated[Settings, Depends(get_settings)]
DbDep = Annotated[SerializedConnection, Depends(get_db)]
RegistryDep = Annotated[ReleaseRegistry, Depends(get_registry)]


def require_admin(
    settings: SettingsDep,
    x_admin_key: Annotated[str | None, Header(alias="X-Admin-Key")] = None,
) -> None:
    """Per-environment admin key, constant-time comparison, fails closed (docs/06:133, T-SEC-01)."""
    if x_admin_key is None:
        raise HTTPException(status_code=401, detail="admin_key_required")
    expected = settings.admin_key.get_secret_value() if settings.admin_key else ""
    if not expected or not hmac.compare_digest(x_admin_key.encode(), expected.encode()):
        raise HTTPException(status_code=403, detail="admin_key_invalid")


AdminDep = Depends(require_admin)


async def validation_error_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    """422 that names the offending location and error type but never echoes submitted values."""
    errors = [{"loc": list(err.get("loc", ())), "type": err.get("type", "invalid")} for err in exc.errors()]
    return JSONResponse(status_code=422, content={"detail": errors})
