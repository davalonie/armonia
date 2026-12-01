import asyncio

import db
from services import navidrome_client as nd


def test_personal_library_is_created_and_assigned_only_to_its_owner(tmp_path, monkeypatch):
    music = tmp_path / "music"
    music.mkdir()
    monkeypatch.setattr(nd, "MUSIC_DIR", str(music))
    monkeypatch.setattr(nd.safe_files, "MUSIC_DIR", str(music))
    monkeypatch.setattr(nd, "ensure_provisioner", lambda *a, **k: asyncio.sleep(0))

    libraries = [{"id": 1, "path": "/music/shared"}]
    calls = []

    async def items(resource, manager):
        assert manager == nd.PROVISIONER_USERNAME
        return ([{"id": "nav-user-1", "userName": "alice", "isAdmin": False}]
                if resource == "user" else list(libraries))

    async def request(method, path, *, params=None, payload=None):
        calls.append((method, path, payload))
        if method == "POST":
            libraries.append({"id": 8, "path": payload["path"]})
            return {"id": 8, **payload}
        return []

    saved = []
    monkeypatch.setattr(nd, "_admin_items", items)
    monkeypatch.setattr(nd, "_admin_request", request)
    monkeypatch.setattr(db, "set_user_library", lambda *args: saved.append(args))

    result = asyncio.run(nd.provision_user_library({"id": "local-id", "username": "alice"}))

    expected_path = (music / "users" / "local-id").as_posix()
    assert result == ("nav-user-1", 8, expected_path)
    assert (music / "users" / "local-id").is_dir()
    assert calls == [
        ("POST", "library/", {"name": "Requiem - alice", "path": expected_path, "defaultNewUsers": False}),
        ("PUT", "user/nav-user-1/library/", {"libraryIds": [8]}),
    ]
    assert saved == [("local-id", "nav-user-1", 8, expected_path)]


def test_legacy_admin_is_migrated_to_the_private_provisioner(monkeypatch):
    monkeypatch.setattr(nd, "_provisioner_ready", False)
    monkeypatch.setattr(nd, "NAVIDROME_EXTAUTH_USER_HEADER", "X-Requiem-User")
    calls = []

    async def ping(username, salt, token):
        return {"status": "ok"}

    checks = []

    async def admin(username, salt, token):
        if username == nd.PROVISIONER_USERNAME:
            checks.append(username)
            return len(checks) > 1
        return username == "legacy-admin"

    async def items(resource, manager):
        if manager == "legacy-admin":
            return [{"id": "system", "userName": nd.PROVISIONER_USERNAME, "isAdmin": False}]
        return [{"id": "legacy", "userName": "legacy-admin", "isAdmin": True}]

    async def request(manager, method, path, *, params=None, payload=None):
        calls.append((manager, method, path, payload))
        return None

    monkeypatch.setattr(nd, "ping", ping)
    monkeypatch.setattr(nd, "is_admin", admin)
    monkeypatch.setattr(nd, "_admin_items", items)
    monkeypatch.setattr(nd, "_native_request", request)

    asyncio.run(nd.ensure_provisioner(("legacy-admin", "salt", "token")))

    assert nd._provisioner_ready
    assert calls == [
        ("legacy-admin", "PUT", "user/system/", {
            "userName": nd.PROVISIONER_USERNAME,
            "name": "",
            "email": "",
            "isAdmin": True,
            "scrobbleFilter": "",
        }),
        (nd.PROVISIONER_USERNAME, "PUT", "user/legacy/", {
            "userName": "legacy-admin",
            "name": "",
            "email": "",
            "isAdmin": False,
            "scrobbleFilter": "",
        }),
    ]
