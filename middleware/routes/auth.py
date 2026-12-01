import logging
import time
from collections import deque
from threading import Lock

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from auth import COOKIE_NAME, check_web_request, get_current_session
from config import COOKIE_SECURE
from db import create_session, delete_session, get_user
from homelab.models import owner as identity_owner
from services import stream_buffer
from services.navidrome_client import (
    ensure_provisioner,
    make_credentials,
    music_folders,
    ping,
    provision_user_library,
)
from services.navidrome_client import (
    is_admin as navidrome_is_admin,
)
from services.passwords import verify_password

router = APIRouter()
log = logging.getLogger(__name__)

# Throttle login attempts per client to blunt credential brute-forcing. We only
# count genuine credential rejections (not Navidrome-unreachable errors), so a
# flaky backend can't lock legitimate users out.
_LOGIN_WINDOW_S = 300
_LOGIN_MAX_FAILURES = 8
_login_failures: dict[str, deque] = {}
_login_lock = Lock()


def _client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _is_rate_limited(key: str) -> bool:
    now = time.time()
    with _login_lock:
        dq = _login_failures.get(key)
        if not dq:
            return False
        while dq and dq[0] <= now - _LOGIN_WINDOW_S:
            dq.popleft()
        if not dq:
            _login_failures.pop(key, None)
            return False
        return len(dq) >= _LOGIN_MAX_FAILURES


def _record_failure(key: str) -> None:
    with _login_lock:
        _login_failures.setdefault(key, deque()).append(time.time())


def _clear_failures(key: str) -> None:
    with _login_lock:
        _login_failures.pop(key, None)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=1, max_length=1024)


@router.post("/api/login")
async def login(body: LoginRequest, request: Request, response: Response):
    web = request.headers.get("x-music-client") == "web"
    if web:
        check_web_request(request)
    key = _client_key(request)
    if _is_rate_limited(key):
        raise HTTPException(status_code=429, detail="too many login attempts; try again later")

    user = get_user(body.username)
    if not user or not user["is_active"] or not verify_password(body.password, user["password_hash"]):
        _record_failure(key)
        raise HTTPException(status_code=401, detail="invalid credentials")
    username = user["username"]

    # Navidrome trusts only the Requiem container and receives this identity via
    # its ExtAuth header. Password verification and account roles stay local.
    salt, token = make_credentials(body.password)
    try:
        r = await ping(username, salt, token)
        authed = r.get("status") == "ok"
    except Exception as exc:
        # Navidrome unreachable/errored. This is NOT a bad-credential attempt, so
        # don't count it against the rate limit and don't disguise it as a 401 —
        # log the real cause and tell the client the music server is down.
        log.warning("login ping to Navidrome failed (%s)", type(exc).__name__)
        raise HTTPException(status_code=502, detail="music server unreachable") from exc

    if not authed:
        raise HTTPException(status_code=502, detail="Navidrome rejected the Requiem identity")
    _clear_failures(key)

    # Older installs may already have made the first Requiem account the
    # Navidrome admin. Use it once to create the private manager, then demote it
    # before opening a Requiem session so admin status cannot bypass library ACLs.
    try:
        if await navidrome_is_admin(username, salt, token):
            if not user["is_admin"]:
                raise HTTPException(403, "Navidrome administrator is not a Requiem administrator")
            await ensure_provisioner((username, salt, token))
    except HTTPException:
        raise
    except Exception as exc:
        log.warning("Navidrome administrator migration failed (%s)", type(exc).__name__)
        raise HTTPException(status_code=503, detail="Navidrome account isolation is not ready") from exc

    try:
        folders = await music_folders(username, salt, token)
        assigned_id = user.get("library_id")
        assigned_path = user.get("library_path")
        accessible_ids = {int(folder["id"]) for folder in folders}
        if assigned_id is None or assigned_path is None or accessible_ids != {int(assigned_id)}:
            _, assigned_id, assigned_path = await provision_user_library(user)
            folders = await music_folders(username, salt, token)
            accessible_ids = {int(folder["id"]) for folder in folders}
        if accessible_ids != {int(assigned_id)}:
            raise RuntimeError("Navidrome did not restrict the account to its personal library")
    except Exception as exc:
        log.warning("personal Navidrome library setup failed (%s)", type(exc).__name__)
        raise HTTPException(status_code=503, detail="personal music library is not ready") from exc

    sid = create_session(username, salt, token, assigned_path, is_admin=bool(user["is_admin"]),
                         library_id=int(assigned_id), user_id=user["id"])
    response.headers["Cache-Control"] = "no-store"
    if web:
        response.set_cookie(COOKIE_NAME, sid, httponly=True, secure=COOKIE_SECURE,
                            samesite="strict", max_age=30 * 86400, path="/")
        return {"username": username, "userId": user["id"], "isAdmin": bool(user["is_admin"])}
    return {"sessionId": sid, "username": username, "userId": user["id"], "isAdmin": bool(user["is_admin"])}


@router.post("/api/logout")
async def logout(response: Response, sess: dict = Depends(get_current_session)):
    delete_session(sess["id"])
    stream_buffer.forget(identity_owner(sess))  # Buffered audio does not outlive the session.
    response.delete_cookie(COOKIE_NAME, path="/", secure=COOKIE_SECURE, httponly=True, samesite="strict")
    return {"ok": True}


@router.get("/api/me")
async def me(sess: dict = Depends(get_current_session)):
    return {"username": sess["username"], "userId": sess.get("user_id"), "isAdmin": bool(sess.get("is_admin"))}
