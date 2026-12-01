# Requiem

Requiem is a self-hosted music service with administrator-managed accounts and personal music libraries. Navidrome serves each account's library, play history, and statistics; Requiem provisions users and libraries and owns the web interface. Downloaded audio is stored once and linked into the owner's library.

## Start Requiem

Requires Docker Engine and Docker Compose. From the project root:

```sh
docker compose -f compose.requiem.yaml up -d --build
```

Open `http://localhost:8000`. On a new installation, Requiem first provisions a private Navidrome administrator identity, then shows the form to create the local administrator account. The administrator can add or disable accounts in **Settings → Account → Requiem accounts**. Each account receives its own Navidrome library on first login.

Compose creates the persistent directories under `runtime/` and prepares `runtime/music` for the application user. Stopping and restarting the stack preserves accounts, Navidrome's catalog, settings, and music. Configuration options and volume paths are in [the first-run guide](docs/requiem-first-run.md).

## Current rebuild scope

This branch replaces Navidrome-managed login with Requiem accounts and personal Navidrome libraries. A private internal Navidrome administrator provisions those libraries; local users are ordinary Navidrome users with access to one library. Navidrome retains per-account play history and statistics, while Requiem keeps its additional account-scoped activity data. Downloaded audio is deduplicated in a hidden object store and hard-linked into the owner's library. Koito is not part of this Compose stack. Playlists remain private to their owner; explicit sharing is not implemented yet.

The current web interface is Spanish. The Android client can create the first administrator and sign in with Requiem accounts; its remaining visual redesign is separate work.

## Credits and license

Requiem is a derivative work of Kobser, by Stefan Muri and contributors, distributed under GPL-3.0. [Original project](https://github.com/stefan-muri/kobser).

Requiem is distributed under GPL-3.0. [License text](LICENSE).
