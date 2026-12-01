"""Private Requiem history adapter. Separate listener: NEVER publish port 8001.

The random URL grants only a user's top artists, not sessions or write access.
Access logging is disabled on this listener. It is reachable from private service
networks only. Possession of another user's URL grants that limited read scope.
"""
import time

from typing import Literal

from fastapi import FastAPI, Query

from homelab import discovery_profile, listening_stats
from homelab.integrations import bridge_owner

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


@app.get("/history/{capability}/apis/web/v1/top/artists")
async def artists(capability: str, period: Literal["week", "month", "year", "always"] = "month",
                  page: int = Query(default=1, ge=1, le=2),
                  limit: int = Query(default=50, ge=1, le=50)):
    user = bridge_owner(capability)
    start = (page - 1) * limit
    rows = listening_stats.summary(user, period, int(time.time()))["artists"][start:start + limit]
    ranking = {"items": [{"item": {"name": row["name"]}} for row in rows]}
    return discovery_profile.cached_ranking(user, ranking)
