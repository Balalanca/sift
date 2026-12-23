import os
import secrets
import sqlite3
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock

import httpx
import ijson
from fastapi import BackgroundTasks, Body, FastAPI, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse
from pydantic import StrictBool

from . import concepts, gateway, supply
from .curation import controls, organize, rule
from .db import database
from .discovery import MAX_RUNS, Public, Search, discover, metadata, reserve
from .evaluation import replay
from .home import announcement, phrases, subject_root, subject_tags, work_key
from .model import NEURAL, public_profile, rebuild, summarize
from .next_page import NextPage
from .ranking import Action, Settings, Video, available, record, refresh, seed, settings
from .takeout import LIMIT, ingest
from .topics import ambiguous_audio, english, recheck_case

ORIGIN = "chrome-extension://aclfadmiahemgelnmdbjdpbipdnceiap"
HOST = "127.0.0.1:49321"
TABLES = (
    "events",
    "creator_links",
    "videos",
    "imports",
    "snapshot",
    "impressions",
    "origin",
    "checks",
    "candidates",
    "actions",
    "preferences",
)


class YouTubeSearch(Search, extra="forbid"):
    consent: StrictBool = False


def create_app(path: Path) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    token = secrets.token_urlsafe(32)
    lock = Lock()
    refill = Lock()
    queued = NextPage(path.resolve())
    first_view = Lock()
    app.state.refill = refill
    progress = {"stage": "Idle"}

    @app.exception_handler(sqlite3.OperationalError)
    async def busy(request: Request, error: sqlite3.OperationalError):
        return JSONResponse(
            {
                "detail": "Local storage is busy or unavailable. Check disk space and try again."
            },
            503,
        )

    @app.middleware("http")
    async def guard(request: Request, call_next):
        headers = request.headers
        route = request.url.path
        if headers.get("host") != HOST:
            return JSONResponse({}, 403)
        if route != "/health":
            if headers.get("origin") != ORIGIN:
                return JSONResponse({}, 403)
            if route != "/session" and not secrets.compare_digest(
                headers.get("authorization", "").encode(), f"Bearer {token}".encode()
            ):
                return JSONResponse({}, 401)
            size = headers.get("content-length", "")
            if (
                not size.isdecimal()
                or len(size) > 10
                or int(size) > (LIMIT + 65536 if route == "/import" else 4_000_000)
            ):
                return JSONResponse({}, 413)
        import time

        if route != "/health":
            app.state.inflight = getattr(app.state, "inflight", 0) + 1
        try:
            response = await call_next(request)
        finally:
            if route != "/health":
                app.state.inflight -= 1
                app.state.last_request = time.monotonic()
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/health")
    def health():
        return {"status": "ok", "version": "0.9.6"}

    @app.post("/session")
    def session():
        return {"token": token}

    @app.post("/progress")
    def status():
        return progress

    @app.post("/state")
    def state(tasks: BackgroundTasks):
        with database(path) as db:
            data = public_profile(db)
            # Do not delay the visible feed. Prepare once on first use of
            # an existing profile, never on an idle launch or health probe.
            if (
                data.get("version") == NEURAL
                and not first_view.locked()
                and db.execute(
                    "SELECT 1 FROM candidates WHERE source!='starter' LIMIT 1"
                ).fetchone()
                and first_view.acquire(False)
            ):
                tasks.add_task(queued.prepare)
            usage = db.execute(
                "SELECT attempts,max(0,last+20-unixepoch()) FROM usage WHERE day=date('now')"
            ).fetchone()
            ratings = dict(
                db.execute(
                    "SELECT kind,count(*) FROM actions WHERE active=1 AND kind IN ('worth','reject') GROUP BY kind"
                )
            )
            metrics = dict(
                db.execute("""SELECT count(*) impressions,count(distinct video) distinct_picks,
                count(distinct creator) creators, count(distinct batch) batches
                FROM impressions JOIN candidates ON candidates.id=video""").fetchone()
            )
            return dict(
                last_actions=[
                    dict(r)
                    for r in db.execute("""SELECT video id,creator,title,kind,created FROM actions
                  WHERE id IN (SELECT max(id) FROM actions WHERE active=1 GROUP BY video)
                  ORDER BY id DESC LIMIT 50""")
                ],
                outcomes=[
                    dict(r)
                    for r in db.execute("""WITH picks AS (
                   SELECT video,min(created) first FROM impressions GROUP BY video)
                   SELECT kind,count(*) total FROM actions a JOIN picks p ON a.video=p.video
                   WHERE a.active=1 AND a.kind IN ('worth','reject') AND a.created>=p.first GROUP BY kind""")
                ],
                graph=concepts.GRAPH.is_file(),
                gateway=gateway.enabled(),
                ratings=ratings,
                liked=[
                    r[0]
                    for r in db.execute(
                        "SELECT video FROM actions WHERE active=1 AND kind='worth'"
                    )
                ],
                metrics=metrics,
                remaining=MAX_RUNS - (usage[0] if usage else 0),
                cooldown=usage[1] if usage else 0,
                supply=(
                    db.execute("SELECT status FROM supply").fetchone()
                    or ["Ready to start"]
                )[0],
                has_inventory=bool(
                    db.execute(
                        "SELECT 1 FROM candidates WHERE source!='starter' LIMIT 1"
                    ).fetchone()
                ),
                catalogue=db.execute("SELECT count(*) FROM candidates").fetchone()[0],
                stats=data["stats"],
                sample=data.get("sample", 0),
                total=data.get("total", 0),
                languages=data.get("languages", {}),
                version=data.get("version"),
                built=data.get("created"),
                training=data.get("training"),
                interests=organize(
                    data.get("atlas", []), settings(db).weights, settings(db).moves
                ),
                settings=settings(db),
                feed=available(db, True),
                previous=[
                    batch
                    for offset in range(1, 5)
                    if (batch := available(db, True, offset=offset))
                ],
                linked_channels=db.execute(
                    "SELECT count(distinct channel) FROM creator_links JOIN videos ON video=videos.id"
                ).fetchone()[0],
                engine_version="0.9.6",
                saved=[
                    dict(r)
                    for r in db.execute(
                        "SELECT a.video id,a.title,a.creator,c.status,c.checked FROM actions a LEFT JOIN checks c ON a.video=c.video WHERE active=1 AND kind='save' ORDER BY a.id DESC"
                    )
                ],
                blocks=[
                    dict(r)
                    for r in db.execute(
                        "SELECT video id,title,creator FROM actions WHERE active=1 AND kind='block'"
                    )
                ],
            )

    @app.post("/import")
    def history(file: UploadFile):
        if not lock.acquire(False):
            raise HTTPException(409, "An import is running.")
        try:
            progress.update(stage="Reading history")
            with database(path) as db:
                db.execute("BEGIN IMMEDIATE")
                before = db.total_changes
                counts = ingest(
                    db,
                    file.file,
                    lambda n: progress.update(stage=f"Read {n:,} entries"),
                )
                seed(db)
                # A duplicate import writes only its import receipt. Rebuild on
                # changed metadata, new rows or the next UTC day for recency.
                unchanged = db.total_changes - before == 1
                today = datetime.now(UTC).date().isoformat()
                if (
                    not unchanged
                    or str(public_profile(db).get("created", ""))[:10] != today
                ):
                    progress.update(stage="Learning interests")
                    rebuild(db, lambda stage: progress.update(stage=stage))
                if not db.execute("SELECT 1 FROM impressions").fetchone():
                    refresh(db)
            return counts
        except (
            ValueError,
            ijson.JSONError,
            zipfile.BadZipFile,
            RuntimeError,
            EOFError,
            OverflowError,
        ) as error:
            raise HTTPException(
                400,
                "Check the file. Choose an unencrypted Takeout ZIP or watch history JSON up to 512 MiB.",
            ) from error
        finally:
            progress.update(stage="Idle")
            lock.release()

    @app.post("/catalogue")
    def catalogue(items: list[Video] = Body(min_length=1, max_length=5000)):
        with database(path) as db:
            inserted = db.executemany(
                "INSERT OR IGNORE INTO candidates VALUES(?,?,?,'independent',?,?)",
                [(v.id, v.title, v.creator, v.seconds, v.language) for v in items],
            )
            if inserted.rowcount and public_profile(db).get("version") != NEURAL:
                rebuild(db)
        return {"received": len(items), "added": inserted.rowcount}

    @app.post("/focus")
    def focus(key: str = Body(embed=True, min_length=1, max_length=160)):
        with database(path) as db:
            prefs = settings(db)
            atlas = public_profile(db).get("atlas", [])
            keys = {p["label"] for p in atlas} | {
                p["label"] + "/" + c["label"]
                for p in atlas
                for c in p.get("children", [])
            }
            if key not in keys:
                raise HTTPException(400, "Unknown interest")
            pool = controls(
                available(db, rotate=True), prefs.weights, atlas, prefs.moves, key
            )
            if prefs.audio_check and prefs.exploration == 100:
                verified = {
                    r[0][6:]
                    for r in db.execute(
                        "SELECT key FROM public_cache WHERE key LIKE 'audio:%' AND payload='en' AND expires>unixepoch()"
                    )
                }
                pool = [v for v in pool if v["id"] in verified]
            seen: set[str] = set()
            picks = []
            for item in sorted(pool, key=lambda v: v.get("last_batch") or 0):
                name = item["creator"].strip().casefold()
                if name not in seen and item["source"] != "starter":
                    seen.add(name)
                    picks.append(item)
                if len(picks) == 15:
                    break
            return {"feed": picks}

    @app.post("/evaluate")
    def evaluate():
        with lock, database(path) as db:
            return replay(db)

    @app.post("/concepts")
    def concepts_for(search: Search):
        return {"terms": concepts.expand(search.topic)}

    @app.post("/youtube")
    def youtube(search: YouTubeSearch):
        if not search.consent:
            raise HTTPException(403, "Review the YouTube search terms first.")
        with lock, database(path) as db, httpx.Client(trust_env=False) as client:
            return gateway.search(db, client, search.topic.strip())

    @app.post("/discover")
    def online(search: Search):
        if not lock.acquire(False):
            raise HTTPException(409, "An import or online lookup is running.")
        try:
            with database(path) as db:
                if (
                    len(
                        {
                            v["creator"].strip().casefold()
                            for v in available(db)
                            if not search.personal or v["source"] != "starter"
                        }
                    )
                    >= 15
                ):
                    db.execute("BEGIN IMMEDIATE")
                    added = refresh(db)
                    if added == 15 or (added and not search.personal):
                        return {"added": added, "local": True}
                    db.rollback()
                try:
                    reserve(db)
                except ValueError as exc:
                    raise HTTPException(429, str(exc)) from exc
                with httpx.Client(trust_env=False) as client:
                    result = discover(
                        db, search, client, lambda stage: progress.update(stage=stage)
                    )
                if result["found"] and public_profile(db).get("version") != NEURAL:
                    rebuild(db)
                progress.update(stage="Ranking locally")
                return {**result, "added": refresh(db)}
        finally:
            progress.update(stage="Idle")
            lock.release()

    @app.post("/check")
    def check_saved():
        if not lock.acquire(False):
            raise HTTPException(409, "Another lookup is running.")
        try:
            with database(path) as db, httpx.Client(trust_env=False) as client:
                ids = db.execute("""SELECT video FROM actions WHERE kind='save' AND active=1 AND video NOT IN
                   (SELECT video FROM checks WHERE checked>datetime('now','-7 days')) ORDER BY id DESC LIMIT 10""").fetchall()
                if not ids:
                    return {"checked": 0}
                try:
                    reserve(db)
                except ValueError as exc:
                    raise HTTPException(429, str(exc)) from exc
                public = Public(client, db)
                statuses = []
                for row in ids:
                    info = metadata(public, row[0])
                    if info.get("author_name") or info.get("unavailable"):
                        statuses.append(
                            (
                                row[0],
                                "available"
                                if info.get("author_name")
                                else "unavailable",
                            )
                        )
                public.persist()
                db.executemany(
                    "INSERT OR REPLACE INTO checks(video,status) VALUES(?,?)", statuses
                )
                return {"checked": len(statuses), "issues": sorted(public.issues)}
        finally:
            lock.release()

    @app.post("/refresh")
    def batch(tasks: BackgroundTasks):
        if not lock.acquire(False):
            raise HTTPException(409, "A refresh or import is already running.")
        try:
            with database(path) as db:
                db.execute("BEGIN IMMEDIATE")
                seed(db)
                if supply.active(db):
                    tasks.add_task(supply.update, path, refill)
                if db.execute(
                    "SELECT 1 FROM candidates WHERE source!='starter' LIMIT 1"
                ).fetchone():
                    count = queued.take(db) or refresh(
                        db, rotate=True, memo=queued.memo
                    )
                    if count:
                        tasks.add_task(queued.prepare)
                    returning = (
                        sum(c["returning_pick"] for c in available(db, True))
                        if count
                        else 0
                    )
                    return {"added": count - returning, "returning": returning}
                return {"added": refresh(db)}
        finally:
            lock.release()

    @app.post("/rebuild")
    def train():
        with database(path) as db:
            db.execute("BEGIN IMMEDIATE")
            rebuild(db)
        return {}

    @app.post("/action")
    def feedback(action: Action):
        with database(path) as db:
            if not record(db, action):
                return {"changed": False}
            if action.kind in ("worth", "more", "less", "reject", "undo"):
                summarize(db)
        return {"changed": True}

    @app.post("/settings")
    def preferences(values: Settings, tasks: BackgroundTasks):
        with database(path) as db:
            db.execute(
                "INSERT OR REPLACE INTO preferences VALUES(1,?)",
                (values.model_dump_json(),),
            )
            if supply.active(db):
                tasks.add_task(supply.update, path, refill)
        return {}

    @app.post("/export")
    def export():
        with database(path) as db:
            db.execute("BEGIN")
            return {
                table: [dict(r) for r in db.execute(f"SELECT * FROM {table}")]
                for table in TABLES
            }

    @app.post("/delete")
    def delete():
        with lock, database(path) as db:
            queued.clear()
            rule.cache_clear()
            announcement.cache_clear()
            work_key.cache_clear()
            subject_root.cache_clear()
            english.cache_clear()
            recheck_case.cache_clear()
            ambiguous_audio.cache_clear()
            phrases.cache_clear()
            subject_tags.cache_clear()
            for table in (
                *TABLES,
                "channels",
                "creator_checks",
                "public_links",
                "supply",
                "summary",
                "embeddings",
                "title_language",
                "usage",
                "public_cache",
            ):
                db.execute(f"DELETE FROM {table}")
        return {}

    return app


app = create_app(
    Path(os.getenv("LOCALAPPDATA", Path.home() / ".local/share"))
    / "Sift"
    / "profile.sqlite3"
)
