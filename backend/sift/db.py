import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path

SCHEMA = """
BEGIN IMMEDIATE;
CREATE TABLE IF NOT EXISTS videos(id TEXT PRIMARY KEY,title TEXT,creator TEXT);
CREATE TABLE IF NOT EXISTS events(video TEXT REFERENCES videos, stamp TEXT, PRIMARY KEY(video,stamp));
CREATE INDEX IF NOT EXISTS chronological ON events(stamp);
CREATE TABLE IF NOT EXISTS imports(id INTEGER PRIMARY KEY, created TEXT DEFAULT CURRENT_TIMESTAMP, added INTEGER, duplicates INTEGER, skipped INTEGER);
CREATE TABLE IF NOT EXISTS snapshot(id INTEGER PRIMARY KEY, payload TEXT);
CREATE TABLE IF NOT EXISTS candidates(id TEXT PRIMARY KEY,title TEXT,creator TEXT,source TEXT,seconds INTEGER,language TEXT);
CREATE TABLE IF NOT EXISTS impressions(batch INTEGER,video TEXT REFERENCES candidates,reason TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(batch,video));
CREATE TABLE IF NOT EXISTS actions(id INTEGER PRIMARY KEY,video TEXT,title TEXT,creator TEXT,kind TEXT,source TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP,active INTEGER DEFAULT 1);
CREATE UNIQUE INDEX IF NOT EXISTS active_action ON actions(video,kind) WHERE active=1;
CREATE TABLE IF NOT EXISTS preferences(id INTEGER PRIMARY KEY,payload TEXT);
PRAGMA user_version=1;
COMMIT;
"""


V2 = """
BEGIN IMMEDIATE;
CREATE TABLE IF NOT EXISTS embeddings(digest TEXT PRIMARY KEY, vector BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS public_cache(key TEXT PRIMARY KEY, payload TEXT NOT NULL, expires INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS origin(video TEXT PRIMARY KEY REFERENCES candidates,story TEXT,created TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS usage(day TEXT PRIMARY KEY, attempts INTEGER NOT NULL, last INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS checks(video TEXT PRIMARY KEY,status TEXT,checked TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE INDEX IF NOT EXISTS recent_impressions ON impressions(created,video);
CREATE INDEX IF NOT EXISTS active_votes ON actions(active,kind);
CREATE TABLE IF NOT EXISTS summary(id INTEGER PRIMARY KEY,payload TEXT NOT NULL);
PRAGMA user_version=2;
COMMIT;
"""


V3 = """
BEGIN IMMEDIATE;
CREATE TABLE IF NOT EXISTS channels(id TEXT PRIMARY KEY,due INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS supply(id INTEGER PRIMARY KEY,due INTEGER,day INTEGER,requests INTEGER,status TEXT);
COMMIT;
"""


@contextmanager
def database(path: Path) -> Iterator[sqlite3.Connection]:
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=10)) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA secure_delete=ON")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version == 0:
            db.executescript(SCHEMA)
        if version < 2:
            db.executescript(V2)
        elif version > 2:
            raise RuntimeError("Unsupported database version")
        if not db.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='channels'"
        ).fetchone():
            db.executescript(V3)
        db.execute(
            "CREATE TABLE IF NOT EXISTS creator_links(video TEXT PRIMARY KEY,channel TEXT NOT NULL)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS creator_checks(channel TEXT PRIMARY KEY,due INTEGER NOT NULL)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS public_links(video TEXT PRIMARY KEY,channel TEXT NOT NULL)"
        )
        db.execute(
            "CREATE TABLE IF NOT EXISTS title_language(digest BLOB PRIMARY KEY,accepted INTEGER NOT NULL)"
        )
        db.execute(
            "CREATE INDEX IF NOT EXISTS impressions_by_video ON impressions(video,batch)"
        )
        with db:
            expired = db.execute("""SELECT c.id,c.title FROM candidates c JOIN origin o ON o.video=c.id
              WHERE c.source='uploads' AND o.created<=datetime('now','-28 days')""").fetchall()
            if db.execute(
                "SELECT 1 FROM public_cache WHERE key LIKE 'uploads:%' AND expires<unixepoch()-604800 LIMIT 1"
            ).fetchone():
                db.execute(
                    "DELETE FROM public_cache WHERE key LIKE 'uploads:%' AND expires<unixepoch()-604800"
                )
                db.commit()
            if expired:
                from hashlib import sha256

                from .encoder import REVISION

                ids = [(row[0],) for row in expired]
                db.executemany(
                    "DELETE FROM embeddings WHERE digest=?",
                    [
                        (sha256((REVISION + row[1]).encode()).hexdigest(),)
                        for row in expired
                    ],
                )
                db.executemany(
                    "DELETE FROM creator_links WHERE video=? AND video NOT IN (SELECT id FROM videos)",
                    ids,
                )
                db.executemany("DELETE FROM impressions WHERE video=?", ids)
                db.executemany("DELETE FROM origin WHERE video=?", ids)
                db.executemany("DELETE FROM candidates WHERE id=?", ids)
                db.commit()
            yield db
