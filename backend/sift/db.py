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
        with db:
            yield db
