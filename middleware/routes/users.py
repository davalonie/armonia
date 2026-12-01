import re
import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator

import db
from auth import get_current_session
from services.navidrome_client import PROVISIONER_USERNAME
from services.passwords import hash_password

router = APIRouter(prefix="/api/admin/users", tags=["accounts"])


class NewUser(BaseModel):
    username: str = Field(min_length=3, max_length=32)
    password: str = Field(min_length=12, max_length=1024)
    is_admin: bool = False

    @field_validator("username")
    @classmethod
    def valid_username(cls, value: str) -> str:
        value = value.strip()
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{2,31}", value):
            raise ValueError("Use letras, números, punto, guion o guion bajo.")
        if value.casefold() == PROVISIONER_USERNAME.casefold():
            raise ValueError("Ese nombre de usuario está reservado por el servicio.")
        return value


class AccountState(BaseModel):
    active: bool


def _require_admin(session: dict) -> None:
    if not session.get("is_admin"):
        raise HTTPException(403, "administrator account required")


@router.get("")
async def users(session: dict = Depends(get_current_session)):
    _require_admin(session)
    return {"users": db.list_users()}


@router.post("")
async def create(body: NewUser, session: dict = Depends(get_current_session)):
    _require_admin(session)
    try:
        return db.create_user(body.username, hash_password(body.password), is_admin=body.is_admin)
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "username already exists") from exc


@router.patch("/{user_id}")
async def set_state(user_id: str, body: AccountState, session: dict = Depends(get_current_session)):
    _require_admin(session)
    if user_id == session.get("user_id") and not body.active:
        raise HTTPException(409, "you cannot disable your own account")
    try:
        changed = db.set_user_active(user_id, body.active)
    except HTTPException:
        raise
    if not changed:
        raise HTTPException(404, "account not found")
    return {"ok": True}
