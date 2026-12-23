import io
import json
import zipfile
from collections import Counter

import numpy as np
import pytest

from sift import encoder
from sift.db import database
from sift.model import public_profile, rebuild, summarize
from sift.ranking import Action, record
from sift.selection import choose, targets
from sift.takeout import ingest


def test_diverse_selection():
    assert targets(70) == {
        "match": 6,
        "new": 3,
        "dormant": 1,
        "familiar": 1,
        "adjacent": 4,
    }
    assert targets(100)["new"] > targets(0)["new"]
    items = [dict(id=str(j), creator=f"c{j // 2}") for j in range(60)]
    topics = [{"center": np.eye(61)[0], "label": "Topic", "state": "Dormant"}]
    vectors = np.eye(61)[1:]
    vectors[:20, 0] = 1
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    picked = choose(
        items, vectors, topics, {"c11", "c12", "c13"}, {}, 70, True, Counter()
    )
    assert len(picked) == 15
    assert len({items[int(i)]["creator"] for i, _ in picked}) == 15
    assert sum("Familiar creator" in r for _, r in picked) <= 1
    assert 1 <= sum("Revisit" in r for _, r in picked) <= 3
    assert len(choose(items, np.ones((60, 1)), [], set(), {}, 0, True, Counter())) == 1


def test_localized(tmp_path):
    file = io.BytesIO()
    items = [
        dict(
            titleUrl="https://youtu.be/abcdefghijk",
            time=1735689600000,
            title="Has visto Cerámica",
        ),
        dict(
            url="https://www.youtube.com/shorts/abcdefghijk",
            timestamp="2025-01-01T01:00:00+01:00",
        ),
        dict(time="2024"),
        None,
    ]
    with zipfile.ZipFile(file, "w") as archive:
        archive.writestr(
            "Takeout/YouTube/historial/historial de reproducciones.json",
            b"\xef\xbb\xbf" + json.dumps(items).encode(),
        )
    with database(tmp_path / "s") as db:
        assert ingest(db, file) == dict(added=1, duplicates=1, skipped=2)
        assert db.execute("SELECT title FROM videos").fetchone()[0] == "Cerámica"


@pytest.mark.skipif(not encoder.installed(), reason="Optional verified model absent")
def test_neural_cache_and_reversal(tmp_path):
    with database(tmp_path / "s") as db:
        vectors = encoder.cached(
            db, ["A cute kitten", "Un gatito lindo", "Repairing a truck"]
        )
        assert vectors.shape == (3, 384)
        assert vectors[0] @ vectors[1] > vectors[0] @ vectors[2]
        db.execute("UPDATE embeddings SET vector=x'01'")
        assert np.allclose(
            vectors,
            encoder.cached(
                db, ["A cute kitten", "Un gatito lindo", "Repairing a truck"]
            ),
        )
        rebuild(db)
        db.commit()
        vote = Action(
            id="abcdefghijk", title="Ceramic pot", creator="Studio", kind="more"
        )
        record(db, vote)
        summarize(db)
        assert public_profile(db)["interests"][0]["state"] == "Provisional"
        db.commit()
        record(db, vote.model_copy(update={"kind": "undo"}))
        summarize(db)
        assert public_profile(db)["interests"] == []


def test_lite_path(tmp_path, monkeypatch):
    monkeypatch.setattr(encoder, "installed", lambda: False)
    with database(tmp_path / "s") as db:
        ingest(
            db,
            io.BytesIO(
                b'[{"url":"https://youtu.be/abcdefghijk","title":"Single","time":1735689600000}]'
            ),
        )
        assert rebuild(db)["version"].startswith("lsa")


def test_previous_snapshot_upgrade_and_corrupt_summary(tmp_path):
    from datetime import UTC, datetime, timedelta

    with database(tmp_path / "synthetic") as db:
        for i in range(3):
            vid = f"sample0000{i}"
            stamp = (datetime.now(UTC) - timedelta(days=60 + i)).isoformat()
            db.execute(
                "INSERT INTO videos VALUES (?,?,?)",
                (vid, "Glazing ceramic pottery", "Studio"),
            )
            db.execute("INSERT INTO events VALUES (?,?)", (vid, stamp))
        for table in ("snapshot", "summary"):
            db.execute(
                f"INSERT INTO {table} VALUES (1,?)",
                (json.dumps({"schema": 2, "stats": {}, "interests": []}),),
            )
        current = public_profile(db)
        assert current["schema"] == 3 and current["stats"]["events"] == 3
        assert current["interests"][0]["state"] == "Temporary"
        assert sum(current["interests"][0]["months"].values()) == 3
        db.execute("UPDATE summary SET payload='{'")
        assert public_profile(db) == current
        assert db.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 3


def test_recover_valid_json_with_invalid_model_shapes(tmp_path, monkeypatch):
    from sift.model import load

    monkeypatch.setattr(encoder, "installed", lambda: False)
    with database(tmp_path / "profile") as db:
        ingest(
            db,
            io.BytesIO(
                b'[{"url":"https://youtu.be/abcdefghijk","title":"Clay lesson","time":1735689600000}]'
            ),
        )
        data = rebuild(db)
        assert data["training"]["import_id"] == 1
        data["interests"][0]["center"] = [0.1] * 500
        db.execute("UPDATE snapshot SET payload=?", (json.dumps(data),))
        fixed = load(db)
        assert len(fixed["interests"][0]["center"]) <= 128
        fixed["interests"][0]["links"] = [1000]
        db.execute("UPDATE summary SET payload=?", (json.dumps(fixed),))
        assert not public_profile(db)["interests"][0]["links"]
        assert db.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 1
