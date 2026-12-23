import io
import json
import zipfile
from pathlib import Path

import ijson
import pytest

from sift.db import database
from sift.model import load, rebuild, stats
from sift.takeout import ingest, normalize

sample = (Path(__file__).parents[2] / "fixtures/synthetic/views.json").read_bytes()


def test_history_and_model(tmp_path):
    with database(tmp_path / "s") as db:
        assert ingest(db, io.BytesIO(sample))["added"] == 10
        assert ingest(db, io.BytesIO(sample))["duplicates"] == 10
        assert stats(db)["repeated"] == 1
        model = rebuild(db)
        assert len(model["interests"]) >= 3
        assert model["sample"] == 9
        assert model == load(db)


def test_zip(tmp_path):
    file = io.BytesIO()
    with zipfile.ZipFile(file, "w") as archive:
        archive.writestr(
            "Takeout/YouTube and YouTube Music/history/watch-history.json", sample
        )
        archive.writestr("Takeout/YouTube/history/search-history.json", b"bad")
    with database(tmp_path / "s") as db:
        assert ingest(db, file)["added"] == 10


def test_invalid(tmp_path):
    with pytest.raises(ijson.JSONError), database(tmp_path / "s") as db:
        ingest(db, io.BytesIO(sample.rstrip()[:-1]))
    with database(tmp_path / "s") as db:
        assert stats(db)["events"] == 0


def test_time():
    row = dict(
        titleUrl="https://music.youtube.com/watch?v=abcdefghijk",
        time="2025-01-01T01:00:00+01:00",
    )
    assert normalize(row) == normalize(dict(row, time="2025-01-01T00:00:00Z"))
    assert not normalize(dict(row, titleUrl="https://evil.example/watch?v=abcdefghijk"))
    assert not normalize(dict(row, time="no"))
    assert not normalize(None)


def test_interrupted(tmp_path):
    data = json.dumps(json.loads(sample) * 600).encode()

    def stop(n):
        raise InterruptedError

    with pytest.raises(InterruptedError), database(tmp_path / "s") as db:
        ingest(db, io.BytesIO(data), stop)
    with database(tmp_path / "s") as db:
        assert stats(db)["events"] == 0
        assert ingest(db, io.BytesIO(data))["duplicates"] == 5990
