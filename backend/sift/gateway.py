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


def registration(db: sqlite3.Connection, client: httpx.Client) -> str:
    key = "gateway:" + ORIGIN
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
    else:
        token = row[0]
    return str(token)


def search(db: sqlite3.Connection, client: httpx.Client, topic: str) -> dict:
    if not enabled():
        raise HTTPException(503, "Search gateway disconnected.")
    if not 2 <= len(topic) <= 64:
        raise HTTPException(400, "Enter a topic first.")
    key = "gateway:" + ORIGIN
    try:
        token = registration(db, client)
        db.commit()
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


class AudioGate:
    """Check only eligible public IDs. Status never becomes a training feature."""

    def __init__(self, db: sqlite3.Connection):
        self.db = db
        self.calls = 0
        self.failed = False
        db.execute(
            "DELETE FROM public_cache WHERE key LIKE 'audio:%' AND expires<=unixepoch()"
        )
        self.labels = {
            key[6:]: label
            for key, label in db.execute(
                "SELECT key,payload FROM public_cache WHERE key LIKE 'audio:%' AND expires>unixepoch()"
            )
        }

    def check(self, ids: list[str]) -> None:
        self.calls += 1
        try:
            if not enabled():
                raise ValueError
            with httpx.Client(timeout=9, trust_env=False) as client:
                token = registration(self.db, client)
                response = client.post(
                    ORIGIN + "/audio",
                    headers={"Authorization": "Bearer " + token},
                    json={"ids": ids},
                )
                if response.status_code == 401:
                    self.db.execute(
                        "DELETE FROM public_cache WHERE key=?", ("gateway:" + ORIGIN,)
                    )
                response.raise_for_status()
                results = response.json()["english"]
                if not isinstance(results, list) or any(
                    not isinstance(i, str) or i not in ids for i in results
                ):
                    raise ValueError
                labels = {vid: ("en" if vid in results else "unknown") for vid in ids}
                self.db.executemany(
                    "INSERT OR REPLACE INTO public_cache VALUES(?,?,unixepoch()+86400)",
                    [("audio:" + i, s) for i, s in labels.items()],
                )
                self.labels.update(labels)
        except (HTTPException, httpx.HTTPError, TypeError, KeyError, ValueError):
            self.failed = True

    def eligible(self, items: list[dict]) -> set[str]:
        # Keep a broad spread of channels in each metadata request.
        accepted = set()
        creators = set()
        pending = []
        for v in items:
            vid = v["id"]
            if self.labels.get(vid) == "en":
                accepted.add(vid)
                creators.add(v["creator"].strip().casefold())
            elif vid not in self.labels and re.fullmatch(ID, vid):
                pending.append(v)
        while len(creators) < 15 and pending and not self.failed and self.calls < 3:
            batch: dict[str, str] = {}
            deferred = []
            for v in pending:
                c = v["creator"].strip().casefold()
                if c in creators:
                    continue
                if c in batch or len(batch) >= 50:
                    deferred.append(v)
                elif english(v["title"]):
                    batch[c] = v["id"]
            if not batch:
                break
            self.check(list(batch.values()))
            for c, vid in batch.items():
                if self.labels.get(vid) == "en":
                    accepted.add(vid)
                    creators.add(c)
            pending = deferred
        return accepted
