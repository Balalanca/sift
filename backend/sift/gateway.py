"""Optional developer-configured search transport. Responses remain separate from learning."""

import re
import sqlite3

import httpx
from fastapi import HTTPException

from .takeout import ID

# The developer sets a public Worker origin only after staging and policy checks.
ORIGIN = ""


def enabled() -> bool:
    return bool(re.fullmatch(r"https://[a-z0-9-]+\.[a-z0-9-]+\.workers\.dev", ORIGIN))


def search(db: sqlite3.Connection, client: httpx.Client, topic: str) -> dict:
    if not enabled():
        raise HTTPException(503, "Search gateway disconnected.")
    if not 2 <= len(topic) <= 64:
        raise HTTPException(400, "Enter a topic first.")
    key = "gateway:" + ORIGIN
    try:
        row = db.execute(
            "SELECT payload FROM public_cache WHERE key=? AND expires>unixepoch()",
            (key,),
        ).fetchone()
        if not row:
            response = client.post(ORIGIN + "/install", json={}, timeout=6)
            response.raise_for_status()
            token = response.json()["token"]
            if not re.fullmatch(r"[a-f0-9]{64}", token):
                raise ValueError
            db.execute(
                "INSERT OR REPLACE INTO public_cache VALUES(?,?,unixepoch()+2591900)",
                (key, token),
            )
            db.commit()
        else:
            token = row[0]
        response = client.post(
            ORIGIN + "/search",
            headers={"Authorization": "Bearer " + token},
            json={"query": topic},
            timeout=10,
        )
        if response.status_code == 401:
            db.execute("DELETE FROM public_cache WHERE key=?", (key,))
            db.commit()
        response.raise_for_status()
        payload = response.json()
        videos = []
        for result in payload["videos"][:25]:
            if (
                re.fullmatch(ID, result["id"])
                and isinstance(result["title"], str)
                and isinstance(result["creator"], str)
            ):
                videos.append({k: result[k] for k in ("id", "title", "creator")})
        return dict(videos=videos, remaining=int(payload["remaining"]))
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 429:
            raise HTTPException(
                429, "Shared search budget or request limit reached. Try later."
            ) from exc
        raise HTTPException(503, "YouTube search temporarily unavailable.") from exc
    except (httpx.HTTPError, TypeError, KeyError, ValueError) as exc:
        raise HTTPException(
            503, "Search unavailable. Your local feed is unchanged."
        ) from exc
