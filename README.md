# Requiem

Requiem is a self-hosted music service with a shared library and separate user accounts. Navidrome scans and serves the common music collection; Requiem owns account login, administrator-managed users, and the web interface.

## Start Requiem

Requires Docker Engine and Docker Compose. From the project root:

```sh
docker compose -f compose.requiem.yaml up -d --build
```

Open `http://localhost:8000`. On a new installation, create the administrator account. The administrator can then add or disable accounts in **Settings → Account → Requiem accounts**. Requiem provisions each Navidrome identity on first login and routes it to the shared catalog.

Compose creates the persistent directories under `runtime/` and prepares `runtime/music` for the application user. Stopping and restarting the stack preserves accounts, Navidrome's catalog, settings, and music. Configuration options and volume paths are in [the first-run guide](docs/requiem-first-run.md).

## Current rebuild scope

This branch replaces Navidrome-managed login with Requiem accounts and a shared music root. Listening events, history, and statistics are stored locally per Requiem account; Koito is not part of the new Compose stack. Playlists remain private to their owner for now, and explicit sharing is still being implemented.

The current web interface is Spanish. The Android client and its package identity have not yet been migrated to the Requiem account model.

## Credits and license

Requiem is a derivative work of Kobser, by Stefan Muri and contributors, distributed under GPL-3.0. [Original project](https://github.com/stefan-muri/kobser).

Requiem is distributed under GPL-3.0. [License text](LICENSE).
