"""Operator-only chronological ranking check on an in-memory local snapshot."""

import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from sift import model, ranking
from sift.home import EvidenceCache


def split(db):
    # This function operates on a private scratch database only. Never edit
    # a real profile, even when the caller supplied a writable connection.
    databases = list(db.execute("PRAGMA database_list"))
    if any(row[2] for row in databases):
        raise ValueError("An in-memory snapshot is required")
    total = db.execute("SELECT count(*) FROM events").fetchone()[0]
    if total < 30:
        raise ValueError("At least 30 events required")
    cutoff = db.execute(
        "SELECT stamp FROM events ORDER BY stamp LIMIT 1 OFFSET ?", (int(total * 0.8),)
    ).fetchone()[0]
    later = {
        r[0]
        for r in db.execute(
            """SELECT DISTINCT video FROM events WHERE stamp>=?
        EXCEPT SELECT video FROM events WHERE stamp<?""",
            (cutoff, cutoff),
        )
    }
    if (
        not later
        or not db.execute(
            "SELECT 1 FROM events WHERE stamp<? LIMIT 1", (cutoff,)
        ).fetchone()
    ):
        raise ValueError("Need distinct earlier and later watches")
    db.execute("DELETE FROM events WHERE stamp>=?", (cutoff,))
    db.execute("DELETE FROM videos WHERE id NOT IN (SELECT video FROM events)")
    db.execute("DELETE FROM actions")
    db.execute("DELETE FROM impressions")
    db.execute("DELETE FROM preferences")
    db.execute("DELETE FROM summary")
    db.execute("DELETE FROM snapshot")
    return later


def evaluate(db, later, mix):
    # Each mix begins at the same historical state, with no votes, aliases,
    # active tuning or exposure data from the future.
    db.execute("SAVEPOINT sample")
    hits = set()
    seen = set()
    result = {}
    memo = EvidenceCache()
    try:
        settings = ranking.Settings(exploration=mix, audio_check=True)
        db.execute("INSERT INTO preferences VALUES(1,?)", (settings.model_dump_json(),))
        for page in range(1, 21):
            if ranking.refresh(db, rotate=True, offline=True, memo=memo):
                picks = ranking.available(db, True)
                seen.update(v["id"] for v in picks)
                hits.update(later.intersection(seen))
            if page in (1, 5, 10, 20):
                result[page] = (len(hits), len(seen))
        return result
    finally:
        db.execute("ROLLBACK TO sample")
        db.execute("RELEASE sample")


def main():
    profile = Path(os.environ["LOCALAPPDATA"]) / "Sift/profile.sqlite3"
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA temp_store=MEMORY")
        with closing(sqlite3.connect(profile.as_uri() + "?mode=ro", uri=True)) as src:
            src.backup(db)
        later = split(db)
        overlap = later.intersection(
            r[0] for r in db.execute("SELECT id FROM candidates")
        )
        print(
            "Later first watches",
            len(later),
            "in current catalogue",
            len(overlap),
            flush=True,
        )
        if not overlap:
            return
        model.rebuild(db)
        for mix in (0, 10, 25, 50):
            print(
                mix,
                "pages (later watches, unique picks)",
                evaluate(db, later, mix),
                flush=True,
            )


if __name__ == "__main__":
    main()
