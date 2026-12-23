"""Optional developer-configured search transport. Responses remain separate from learning."""

import re
import sqlite3

import httpx
from fastapi import HTTPException

from .takeout import ID
from .topics import english

ORIGIN = "https://sift-discovery.avictor-militaru.workers.dev"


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
            if response.status_code == 429:
                raise HTTPException(
                    429,
                    "Registration limit reached. Try after midnight Pacific time. Preview capacity is limited.",
                )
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
            raise HTTPException(
                503, "Search registration expired. Search again to reconnect."
            )
        if response.status_code == 403:
            raise HTTPException(403, "Search access disabled for this installation.")
        response.raise_for_status()
        payload = response.json()
        videos = []
        results = payload["videos"]
        remaining = payload["remaining"]
        if (
            not isinstance(results, list)
            or len(results) > 25
            or type(remaining) is not int
            or not 0 <= remaining <= 3
        ):
            raise ValueError
        for result in results:
            if not (
                re.fullmatch(ID, result["id"])
                and isinstance(result["title"], str)
                and isinstance(result["creator"], str)
            ):
                raise ValueError
            if not english(result["title"]):
                continue
            videos.append({k: result[k] for k in ("id", "title", "creator")})
        return dict(videos=videos, remaining=remaining)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 429:
            raise HTTPException(
                429,
                "Search paused or daily limit reached. Daily allowances reset at midnight Pacific time.",
            ) from exc
        raise HTTPException(503, "YouTube search temporarily unavailable.") from exc
    except (httpx.HTTPError, TypeError, KeyError, ValueError) as exc:
        raise HTTPException(
            503, "Search unavailable. Your local feed is unchanged."
        ) from exc
