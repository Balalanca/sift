"""Opt-in public upload pages for recurring channels. No search terms."""

import re
import sqlite3
import time

import httpx
from fastapi import HTTPException

from . import gateway
from .home import recurring
from .ranking import settings


def allowed(db: sqlite3.Connection) -> bool:
    prefs = settings(db)
    return (
        prefs.replenish
        and prefs.creator_feeds
        and prefs.older_uploads
        and prefs.exploration < 100
        and gateway.enabled()
    )


def advance(db: sqlite3.Connection, client: httpx.Client) -> int:
    from .supply import active, prepared_vectors, valid
    from .topics import ambiguous_audio, english_titles, recheck_case

    if not allowed(db) or not active(db):
        return 0
    now = int(time.time())
    if db.execute(
        "SELECT 1 FROM public_cache WHERE key='uploads:pause' AND expires>?", (now,)
    ).fetchone():
        return 0
    candidates = recurring(db)
    cursors = {
        k[8:]: (v, t)
        for k, v, t in db.execute(
            "SELECT key,payload,expires FROM public_cache WHERE key LIKE 'uploads:%'"
        )
    }
    # Give distinct channels a turn before requesting deeper pages.
    due = [
        c
        for c in candidates
        if re.fullmatch(r"UC[\w-]{22}", c, re.ASCII)
        and cursors.get(c, ("", 0))[1] <= now
    ]
    if not due:
        return 0

    def order(c: str) -> tuple:
        count, days, age = candidates[c]
        return (
            c in cursors,
            not (count >= 4 and days >= 3 and age <= 30),
            cursors.get(c, ("", 0))[1],
            -days / (7 + age),
        )

    channel = min(due, key=order)
    page, when = cursors.get(channel, ("", 0))
    if when < now - 7 * 86400:
        page = ""

    def cache(key: str, value: str, expiry: int) -> None:
        db.execute(
            "INSERT OR REPLACE INTO public_cache VALUES(?,?,?)", (key, value, expiry)
        )

    try:
        token = gateway.registration(db, client)
        db.commit()
        if not allowed(db):
            return 0
        response = client.post(
            gateway.ORIGIN + "/uploads",
            headers={"Authorization": "Bearer " + token},
            json={"uploads": {"channel": channel, "page": page}},
            timeout=16,
        )
        response.raise_for_status()
        data = response.json()
        videos = data["videos"]
        cursor = data["next"]
        if (
            not isinstance(cursor, str)
            or not re.fullmatch(r"[a-zA-Z0-9_=-]{0,192}", cursor)
            or not isinstance(videos, list)
            or len(videos) > 50
        ):
            raise ValueError
        rows = []
        for v in videos:
            if not isinstance(v, dict) or not all(
                isinstance(v.get(k), str) for k in ("id", "title", "creator")
            ):
                raise ValueError
            seconds = v["seconds"]
            if type(seconds) is not int or not 180 < seconds <= 14400:
                continue
            if valid(v["id"], v["title"], v["creator"]):
                rows.append((v["id"], v["title"], v["creator"], seconds))
    except (httpx.HTTPError, HTTPException, ValueError, TypeError, KeyError) as exc:
        if not allowed(db):
            return 0
        code = (
            exc.response.status_code if isinstance(exc, httpx.HTTPStatusError) else None
        )
        if code == 401:
            db.execute(
                "DELETE FROM public_cache WHERE key=?", ("gateway:" + gateway.ORIGIN,)
            )
        if code != 429:
            cache("uploads:" + channel, "", now + 86400)
        cache("uploads:pause", "", now + (3600 if code == 429 else 600))
        db.commit()
        return 0
    if not allowed(db):
        return 0
    fresh = [
        r
        for r in rows
        if not db.execute("SELECT 1 FROM candidates WHERE id=?", (r[0],)).fetchone()
    ]
    vectors = prepared_vectors([r[1] for r in fresh])
    db.execute("BEGIN IMMEDIATE")
    if not allowed(db) or not active(db) or channel not in recurring(db):
        db.rollback()
        return 0
    db.executemany("INSERT OR IGNORE INTO embeddings VALUES(?,?)", vectors)
    english_titles(
        db, [r[1] for r in fresh if recheck_case(r[1]) or ambiguous_audio(r[1])]
    )
    added = 0
    for vid, title, creator, seconds in fresh:
        inserted = db.execute(
            "INSERT OR IGNORE INTO candidates VALUES(?,?,?,'uploads',?,'en')",
            (vid, title, creator, seconds),
        )
        if not inserted.rowcount:
            continue
        added += 1
        db.execute("INSERT OR IGNORE INTO creator_links VALUES(?,?)", (vid, channel))
        db.execute("INSERT INTO origin(video,story) VALUES(?,?)", (vid, "Older upload"))
    cache("uploads:" + channel, cursor, now + (86400 if cursor else 7 * 86400))
    db.commit()
    return added
