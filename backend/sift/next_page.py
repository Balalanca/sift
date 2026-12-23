"""One disposable, offline next page per local engine."""

import sqlite3
import time
from contextlib import closing
from pathlib import Path
from threading import Lock

from .home import EvidenceCache
from .ranking import refresh, settings


class NextPage:
    def __init__(self, path: Path):
        self.path = path
        self.memo = EvidenceCache()
        self.lock = Lock()
        self.pending: (
            tuple[sqlite3.Connection, int, float, list[tuple[str, str]]] | None
        ) = None

    def clear(self) -> None:
        with self.lock:
            self.memo.clear()
            if self.pending:
                self.pending[0].close()
                self.pending = None

    def prepare(self) -> None:
        if not self.lock.acquire(False):
            return
        watcher = None
        try:
            if self.pending:
                prior, revision, expires, _ = self.pending
                if (
                    time.monotonic() <= expires
                    and prior.execute("PRAGMA data_version").fetchone()[0] == revision
                ):
                    return
                prior.close()
                self.pending = None
            if not self.path.exists() or self.path.stat().st_size > 192 * 1024**2:
                return
            watcher = sqlite3.connect(
                self.path.as_uri() + "?mode=ro",
                uri=True,
                check_same_thread=False,
                timeout=1,
            )
            deadline = time.monotonic() + 120
            version = watcher.execute("PRAGMA data_version").fetchone()[0]
            prefs = settings(watcher)
            # Never initiate a metadata request on a speculative refresh.
            checked = prefs.exploration == 100 and prefs.audio_check
            if (
                checked
                and watcher.execute(
                    "SELECT count(*) FROM public_cache WHERE key LIKE 'audio:%' AND payload='en' AND expires>unixepoch()+180"
                ).fetchone()[0]
                < 15
            ):
                return
            with closing(sqlite3.connect(":memory:")) as copy:
                copy.row_factory = sqlite3.Row
                watcher.backup(copy)
                if checked:
                    copy.execute(
                        "DELETE FROM public_cache WHERE key LIKE 'audio:%' AND expires<=unixepoch()+180"
                    )
                if (
                    settings(copy) != prefs
                    or refresh(copy, rotate=True, offline=True, memo=self.memo) != 15
                ):
                    return
                rows = [
                    (r[0], r[1])
                    for r in copy.execute(
                        "SELECT video,reason FROM impressions WHERE batch=(SELECT max(batch) FROM impressions) ORDER BY rowid"
                    )
                ]
                if (
                    len(rows) == 15
                    and version == watcher.execute("PRAGMA data_version").fetchone()[0]
                ):
                    self.pending = (watcher, version, deadline, rows)
                    watcher = None
        except (sqlite3.Error, ValueError, OSError, RuntimeError, MemoryError):
            # A speculative failure never changes the committed feed.
            return
        finally:
            if watcher is not None:
                watcher.close()
            self.lock.release()

    def take(self, db: sqlite3.Connection) -> int:
        # The caller already holds BEGIN IMMEDIATE. External changes invalidate
        # the page, including votes, imports, supply, blocks and slider changes.
        if not self.lock.acquire(False):
            return 0
        try:
            if not self.pending:
                return 0
            watcher, version, expires, rows = self.pending
            self.pending = None
            with closing(watcher):
                if (
                    time.monotonic() > expires
                    or watcher.execute("PRAGMA data_version").fetchone()[0] != version
                ):
                    return 0
            batch = db.execute(
                "SELECT coalesce(max(batch),0)+1 FROM impressions"
            ).fetchone()[0]
            db.executemany(
                "INSERT INTO impressions(batch,video,reason) VALUES(?,?,?)",
                [(batch, *row) for row in rows],
            )
            return len(rows)
        finally:
            self.lock.release()
