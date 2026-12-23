"""Chronological replay must be private and omit later activity."""

import runpy
import sqlite3
from contextlib import closing
from pathlib import Path

import pytest

from sift.db import database


def test_holdout_only_on_memory_and_does_not_count_rewatches(tmp_path):
    replay = runpy.run_path(
        str(Path(__file__).resolve().parents[2] / "experiments/holdout.py")
    )
    path = tmp_path / "fixture"
    with database(path) as db:
        for i in range(30):
            key = str(i % 29)
            db.execute(
                "INSERT OR IGNORE INTO videos VALUES(?, 'A lesson','School')", (key,)
            )
            db.execute("INSERT INTO events VALUES(?,?)", (key, f"2026-01-{i + 1:02}"))
        db.execute("INSERT INTO preferences VALUES(1,'{}')")
        db.execute("INSERT INTO actions(video,kind) VALUES('0','worth')")
        db.execute("INSERT INTO snapshot VALUES(1,'{}')")
        db.commit()
        with pytest.raises(ValueError, match="in-memory"):
            replay["split"](db)
        with closing(sqlite3.connect(":memory:")) as scratch:
            db.backup(scratch)
            assert replay["split"](scratch) == {str(i) for i in range(24, 29)}
            for table in ["preferences", "actions", "snapshot"]:
                assert (
                    scratch.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
                )
            assert scratch.execute("SELECT count(*) FROM videos").fetchone()[0] == 24
        assert db.execute("SELECT count(*) FROM events").fetchone()[0] == 30
        assert db.execute("SELECT count(*) FROM actions").fetchone()[0] == 1
