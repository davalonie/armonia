import logging
import re

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

from auth import check_web_request
from db import create_first_admin, setup_required
from services.navidrome_client import (
    PROVISIONER_USERNAME,
    ensure_provisioner,
    make_credentials,
    ping,
    provision_user_library,
)
from services.navidrome_client import (
    is_admin as navidrome_is_admin,
)
from services.passwords import hash_password

router = APIRouter(prefix="/api/setup", tags=["setup"])
log = logging.getLogger(__name__)


class FirstAdmin(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=12, max_length=1024)

    @field_validator("username")
    @classmethod
    def valid_username(cls, value: str) -> str:
        value = value.strip()
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{2,31}", value):
            raise ValueError("Use letras, números, punto, guion o guion bajo.")
        if value.casefold() == PROVISIONER_USERNAME.casefold():
            raise ValueError("Ese nombre de usuario está reservado por el servicio.")
        return value


@router.get("/status")
async def status():
    return {"required": setup_required()}


@router.post("/admin")
async def create_admin(body: FirstAdmin, request: Request):
    check_web_request(request)
    if not setup_required():
        raise HTTPException(409, "initial setup has already been completed")
    salt, token = make_credentials(body.password)
    # On a fresh database this creates the first Navidrome user and reserves
    # its administrator role. For an existing installation, the supplied name
    # must identify its current Navidrome administrator so we can migrate that
    # role to the private service account without losing the account's history.
    try:
        await ensure_provisioner()
    except Exception as exc:
        if not await navidrome_is_admin(body.username, salt, token):
            log.error("Navidrome provisioner initialization failed (%s)", type(exc).__name__)
            raise HTTPException(
                503,
                "Navidrome ya está inicializado. Para conservar sus datos, introduce el nombre de su administrador actual.",
            ) from exc
        try:
            await ensure_provisioner((body.username, salt, token))
        except Exception as migration_error:
            raise HTTPException(503, "No se pudo migrar la administración de Navidrome.") from migration_error
    # Claim the first local administrator atomically before any network call.
    user = create_first_admin(body.username, hash_password(body.password))
    if user is None:
        raise HTTPException(409, "initial setup has already been completed")
    try:
        response = await ping(body.username, salt, token)
        navidrome_ready = response.get("status") == "ok"
        if navidrome_ready:
            await provision_user_library(user)
    except Exception as exc:
        log.warning("initial personal library provisioning deferred (%s)", type(exc).__name__)
        navidrome_ready = False
    return {"ok": True, "username": user["username"], "navidromeReady": navidrome_ready}
