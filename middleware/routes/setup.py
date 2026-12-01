import logging
import re

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

from auth import check_web_request
from db import create_first_admin, setup_required
from services.navidrome_client import make_credentials, ping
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
        return value


@router.get("/status")
async def status():
    return {"required": setup_required()}


@router.post("/admin")
async def create_admin(body: FirstAdmin, request: Request):
    check_web_request(request)
    if not setup_required():
        raise HTTPException(409, "initial setup has already been completed")
    # Claim the first local administrator atomically before any network call.
    # Only this account can become Navidrome's first ExtAuth-provisioned user.
    user = create_first_admin(body.username, hash_password(body.password))
    if user is None:
        raise HTTPException(409, "initial setup has already been completed")
    salt, token = make_credentials(body.password)
    try:
        response = await ping(body.username, salt, token)
        navidrome_ready = response.get("status") == "ok"
    except Exception as exc:
        log.warning("initial Navidrome provisioning deferred (%s)", type(exc).__name__)
        navidrome_ready = False
    return {"ok": True, "username": user["username"], "navidromeReady": navidrome_ready}
