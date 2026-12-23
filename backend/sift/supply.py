"""Opt-in public inventory. Channel order never depends on profile or queries."""

import hashlib
import json
import random
import re
import sqlite3
import time
from pathlib import Path
from threading import Lock
from xml.etree import ElementTree as ET

import httpx

from .db import database
from .home import evidence, pending
from .ranking import settings
from .takeout import ID
from .topics import english

INDEX = "https://huggingface.co/datasets/sushan98/youtube-creative-commons-15k/resolve/17ef5fe5cdfa3d3ceb4de90a9b546a5d22f53aa1/metadata.jsonl"
DIGEST = "6c1c3309d46f20bc53f1c89b44aa653b62649cf5453bdfbfe9eb7159470bdf8b"
FEED = "https://www.youtube.com/feeds/videos.xml"
CHANNEL = r"UC[A-Za-z0-9_-]{22}"
Row = tuple[str, str, str, int | None]


def valid(vid: str, title: str, creator: str) -> bool:
    return bool(
        re.fullmatch(ID, vid)
        and 6 <= len(title) <= 240
        and 1 <= len(creator) <= 150
        and title.isprintable()
        and creator.isprintable()
        and "http" not in (title + creator).casefold()
        and "#short" not in title.casefold()
        and english(title)
    )


def catalogue(data: bytes) -> tuple[list[str], list[Row]]:
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("Unexpected index")
    channels: set[str] = set()
    rows: list[Row] = []
    for line in data.splitlines():
        v = json.loads(line)
        if v["language"] != "en" or not 180 < v["duration_seconds"] <= 14400:
            continue
        vid, title, creator, channel = (
            v["video_id"],
            v["title"].strip(),
            v["channel_name"].strip(),
            v["channel_id"],
        )
        if re.fullmatch(CHANNEL, channel) and valid(vid, title, creator):
            channels.add(channel)
            rows.append((vid, title, creator, v["duration_seconds"]))
    order = list(channels)
    random.SystemRandom().shuffle(order)
    random.SystemRandom().shuffle(rows)
    return order, rows


def parse_feed(data: bytes, channel: str) -> list[Row]:
    if b"<!" in data.upper().replace(b"<![CDATA[", b""):
        raise ValueError("Unexpected XML declarations")
    root = ET.fromstring(data.decode("utf-8"))
    rows: list[Row] = []
    for item in root.findall("{*}entry")[:15]:
        if item.findtext("{*}channelId") != channel:
            continue
        vid = (item.findtext("{*}videoId") or "").strip()
        title = (item.findtext("{*}title") or "").strip()
        creator = (item.findtext("{*}author/{*}name") or "").strip()
        url = item.find("{*}link")
        if url is None or url.get("href") != "https://www.youtube.com/watch?v=" + vid:
            continue
        if valid(vid, title, creator):
            rows.append((vid, title, creator, None))
    return rows


def fetch(client: httpx.Client, channel: str = "") -> bytes:
    if channel and not re.fullmatch(CHANNEL, channel):
        raise ValueError("Invalid channel")
    url = (
        httpx.URL(FEED, params={"channel_id": channel}) if channel else httpx.URL(INDEX)
    )
    limit = 512000 if channel else 9000000
    for _ in range(3):
        with client.stream("GET", url) as r:
            if (
                not channel
                and r.next_request
                and r.next_request.url.host == "huggingface.co"
                and r.next_request.url.scheme == "https"
            ):
                url = r.next_request.url
                continue
            r.raise_for_status()
            body = bytearray()
            for chunk in r.iter_bytes(65536):
                body.extend(chunk)
                if len(body) > limit:
                    raise ValueError("Oversized catalogue")
            return bytes(body)
    raise ValueError("Unexpected redirect")


def store(db: sqlite3.Connection, rows: list[Row], source: str) -> int:
    return db.executemany(
        "INSERT OR IGNORE INTO candidates VALUES(?,?,?,?,?,'en')",
        [(v, t, c, source, s) for v, t, c, s in rows],
    ).rowcount


def active(db: sqlite3.Connection) -> bool:
    from .model import NEURAL, public_profile

    return settings(db).replenish and public_profile(db).get("version") == NEURAL


def prepared_vectors(titles: list[str]) -> list[tuple[str, bytes]]:
    """Encode new uploads off the profile write lock."""
    from contextlib import closing

    from .encoder import EncoderUnavailable, cached

    if not titles:
        return []
    with closing(sqlite3.connect(":memory:")) as scratch:
        scratch.execute("CREATE TABLE embeddings(digest TEXT PRIMARY KEY,vector BLOB)")
        try:
            cached(scratch, titles)
        except EncoderUnavailable:
            return []
        return scratch.execute("SELECT digest,vector FROM embeddings").fetchall()


def warm(db: sqlite3.Connection, rows: list[Row], source: str) -> None:
    # Encode outside the profile write lock. Make chunks usable as they finish.
    from .topics import ambiguous_audio, english_titles, recheck_case

    for i in range(0, len(rows), 256):
        if not active(db):
            return
        chunk = rows[i : i + 256]
        known = {
            r[0]
            for r in db.execute(
                "SELECT id FROM candidates WHERE id IN ("
                + ",".join("?" for _ in chunk)
                + ")",
                [r[0] for r in chunk],
            )
        }
        batch = [r for r in chunk if r[0] not in known]
        if not batch:
            continue
        vectors = prepared_vectors([r[1] for r in batch])
        db.execute("BEGIN IMMEDIATE")
        if not settings(db).replenish:
            db.rollback()
            return
        db.executemany(
            "INSERT OR IGNORE INTO embeddings VALUES(?,?)",
            vectors,
        )
        english_titles(
            db, [r[1] for r in batch if recheck_case(r[1]) or ambiguous_audio(r[1])]
        )
        store(db, batch, source)
        db.commit()


def index_links(db: sqlite3.Connection, data: bytes) -> None:
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("Unexpected index")
    db.executemany(
        """INSERT OR IGNORE INTO public_links SELECT id,? FROM candidates
        WHERE id=? AND source='commons'""",
        ((v["channel_id"], v["video_id"]) for v in map(json.loads, data.splitlines())),
    )


def related(db: sqlite3.Connection, now: int, limit: int) -> list[str]:
    if not limit:
        return []
    candidates = [
        dict(r)
        for r in db.execute(
            """
        SELECT c.id,c.title,c.creator,l.channel FROM public_links l
        JOIN candidates c ON l.video=c.id JOIN channels ch ON ch.id=l.channel
        WHERE ch.due<=? AND l.channel NOT IN (SELECT channel FROM creator_links)
        AND lower(trim(c.creator)) NOT IN (
           SELECT lower(trim(creator)) FROM videos WHERE creator IS NOT NULL
           UNION SELECT lower(trim(creator)) FROM actions WHERE active=1 AND creator IS NOT NULL)
        AND c.id NOT IN (SELECT id FROM videos UNION SELECT video FROM actions WHERE active=1)
    """,
            (now,),
        )
    ]
    if not candidates:
        return []
    from threadpoolctl import threadpool_limits

    hidden = [
        term.strip().casefold()
        for term in settings(db).suppress.split(",")
        if term.strip()
    ]
    candidates = [
        v for v in candidates if not any(t in v["title"].casefold() for t in hidden)
    ]
    with threadpool_limits(limits=1):
        scores = evidence(db, candidates, True)
    ranked = sorted(
        [v for v in candidates if v["id"] in scores], key=lambda v: -scores[v["id"]][0]
    )
    return list(dict.fromkeys(v["channel"] for v in ranked))[:limit]


def update(path: Path, guard: Lock) -> None:
    if not guard.acquire(False):
        return
    try:
        with database(path) as db, httpx.Client(timeout=8, trust_env=False) as client:
            if not active(db):
                return
            now = int(time.time())
            day = now // 86400
            old = db.execute("SELECT due,day,requests FROM supply").fetchone()
            used = old[2] if old and old[1] == day else 0
            if (old and old[0] > now) or used >= 240:
                return
            seeded = db.execute("SELECT 1 FROM channels LIMIT 1").fetchone()
            db.execute(
                "INSERT OR REPLACE INTO supply VALUES(1,?,?,?,'Updating')",
                (now + 30, day, used),
            )
            db.commit()
            status = "Ready"
            rows: list[Row] = []
            try:
                if not seeded:
                    from threadpoolctl import threadpool_limits

                    data = fetch(client)
                    with threadpool_limits(limits=1):
                        channels, rows = catalogue(data)
                    if not active(db):
                        return
                    warm(db, rows, "commons")
                    db.execute("BEGIN IMMEDIATE")
                    if not active(db):
                        return
                    index_links(db, data)
                    db.executemany(
                        "INSERT OR IGNORE INTO channels VALUES(?,0)",
                        [(c,) for c in channels],
                    )

                else:
                    from .uploads import advance

                    advance(db, client)
                    prefs = settings(db)
                    count = round(8 * (100 - prefs.exploration) / 100)
                    personal = (
                        pending(db, now, min(8 if prefs.exploration < 25 else 2, count))
                        if prefs.creator_feeds
                        else []
                    )
                    matches = (
                        related(db, now, count - len(personal))
                        if prefs.related_feeds and prefs.exploration > 0
                        else []
                    )
                    db.commit()
                    batch = db.execute(
                        "SELECT id FROM channels WHERE due<=? ORDER BY due,rowid LIMIT ?",
                        (now, 8 - len(personal)),
                    ).fetchall()
                    failures = 0
                    for channel in list(
                        dict.fromkeys(personal + matches + [r[0] for r in batch])
                    )[:8]:
                        if channel in matches:
                            current = settings(db)
                            if not current.related_feeds or current.exploration in (
                                0,
                                100,
                            ):
                                break
                        if used >= 240 or not settings(db).replenish:
                            break
                        used += 1
                        if channel in personal:
                            current = settings(db)
                            if not current.creator_feeds or current.exploration == 100:
                                break
                            db.execute(
                                "INSERT OR REPLACE INTO creator_checks VALUES(?,?)",
                                (channel, now + 86400),
                            )
                        else:
                            db.execute(
                                "UPDATE channels SET due=? WHERE id=?",
                                (now + 604800, channel),
                            )
                        db.execute("UPDATE supply SET requests=?", (used,))
                        db.commit()
                        try:
                            parsed = parse_feed(fetch(client, channel), channel)
                            # Keep the canonical channel link for future
                            # matching, including uploads from independent feeds.
                            if channel not in personal and parsed:
                                if not active(db):
                                    return
                                db.executemany(
                                    "INSERT OR IGNORE INTO public_links VALUES(?,?)",
                                    [(r[0], channel) for r in parsed],
                                )
                                db.commit()
                            if channel in personal:
                                db.execute("BEGIN IMMEDIATE")
                                if not settings(db).creator_feeds or not active(db):
                                    db.rollback()
                                    return
                                db.executemany(
                                    "INSERT OR IGNORE INTO creator_links VALUES(?,?)",
                                    [(r[0], channel) for r in parsed],
                                )
                                db.commit()
                            rows.extend(parsed)
                        except httpx.HTTPStatusError as exc:
                            if exc.response.status_code in (404, 410):
                                continue
                            # A single broken feed should not stall all channels.
                            # Preserve global backoff for denial, throttling or outages.
                            if not 500 <= exc.response.status_code < 600 or failures:
                                raise
                            failures += 1
                            retry = now + 1800
                            if channel in personal:
                                db.execute(
                                    "UPDATE creator_checks SET due=? WHERE channel=?",
                                    (retry, channel),
                                )
                            else:
                                db.execute(
                                    "UPDATE channels SET due=? WHERE id=?",
                                    (retry, channel),
                                )
                            db.commit()
                        except (ET.ParseError, ValueError):
                            continue
                    if not active(db):
                        return
                    warm(db, rows, "channel")
            except (httpx.HTTPError, ValueError):
                status = "Offline or paused"
                if seeded and rows and active(db):
                    warm(db, rows, "channel")
            if active(db):
                db.execute(
                    "UPDATE supply SET status=?,due=?",
                    (status, int(time.time()) + (1800 if status != "Ready" else 30)),
                )
    except (sqlite3.Error, ValueError):
        # A concurrent local transaction must never invalidate a successful refresh.
        pass
    finally:
        guard.release()
