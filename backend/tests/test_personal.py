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
    assert targets(70) == {"new": 11, "match": 4}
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
    assert sum("Revisit" in r for _, r in picked) == 4
    assert len(choose(items, np.ones((60, 1)), [], set(), {}, 0, True, Counter())) == 0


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
        assert current["schema"] == 4 and current["stats"]["events"] == 3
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


@pytest.mark.parametrize("percent,new", [(0, 0), (25, 4), (50, 8), (75, 11), (100, 15)])
def test_strict_mix(percent, new):
    items = [dict(id=str(j), creator=f"c{j}") for j in range(40)]
    topics = [dict(center=np.eye(41)[0], label="Chess", state="Established")]
    vectors = np.eye(41)[1:]
    vectors[:20, 0] = 1
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    args = (
        items,
        vectors,
        topics,
        {f"c{i}" for i in range(24, 40)} if 0 < percent <= 50 else {"c20"},
        {"21": -0.25},
        percent,
        True,
        Counter({"c22": 1}),
    )
    picked = choose(*args, excluded={"23"})
    assert len(picked) == 15
    assert sum(int(i) >= 20 for i, _ in picked) == new
    assert not {i for i, _ in picked} & {"20", "21", "22", "23"}
    short = choose(*args, excluded={str(i) for i in range(23, 40)})
    assert len(short) == 15 - new


def test_zero_exploration_no_profile(tmp_path):
    from sift.ranking import refresh

    with database(tmp_path / "cold") as db:
        db.execute("""INSERT INTO preferences VALUES(1,'{"exploration":0}')""")
        db.execute(
            "INSERT INTO candidates VALUES('abc12345678','Ancient pottery','Studio','independent',NULL,'en')"
        )
        assert refresh(db) == 0


def test_weak_fragments_do_not_accumulate_into_feedback():
    from scipy.sparse import csr_matrix

    from sift.ranking import feedback_scores

    examples = csr_matrix(np.tile([1.0, 0.0], (1000, 1)))
    scores = feedback_scores(
        csr_matrix([[0.08, 0.99], [1.0, 0.0]]), examples, np.full(1000, -0.4)
    )
    assert scores[0] == 0 and scores[1] < -0.4


def test_large_profile_discounts_only_shared_similarity():
    topics = [
        dict(center=row, label="Subject", state="Established")
        for row in np.eye(17)[:16]
    ]
    vectors = np.full((4, 17), 0.11)
    vectors[:, 0] = [0.39, 0.47, 0.39, 0.39]
    vectors[2, 1:] = 0
    vectors[:, -1] = np.sqrt(1 - (vectors[:, :-1] ** 2).sum(axis=1))
    items = [dict(id=str(j), creator=str(j)) for j in range(4)]
    picks = choose(
        items, vectors, topics, set(), {}, 100, True, Counter(), excluded={"3"}
    )
    assert [i for i, _ in picks] == ["0"]
    assert "Explore a new subject" in picks[0][1]


def test_successive_unfamiliar_batches_never_repeat_creators():
    # Orthogonal vectors isolate quota and repeat behaviour from the encoder.
    items = [dict(id=str(j), creator=f"Studio {j // 2}") for j in range(98)]
    topics = [dict(center=np.eye(99)[0], label="Gardening", state="Established")]
    vectors = np.eye(99)[1:]
    exposures: Counter[str] = Counter()
    for _ in range(3):
        picks = choose(
            items,
            vectors,
            topics,
            {"studio 0"},
            {"2": -0.8, "3": -0.3},
            100,
            True,
            exposures,
            excluded={"4", "5"},
        )
        assert len(picks) == 15
        names = {items[int(i)]["creator"].casefold() for i, _ in picks}
        assert len(names) == 15 and not names.intersection(exposures)
        assert not names.intersection({"studio 0", "studio 1", "studio 2"})
        exposures.update(names)
    assert len(exposures) == 45


@pytest.mark.skipif(not encoder.installed(), reason="Optional verified model absent")
def test_embedding_length_buckets_preserve_input_order():
    titles = [
        "Blue whales and their migration routes",
        "Pottery",
        "A guide to stained glass",
    ] * 12
    together = encoder.embed(titles)
    references = encoder.embed(titles[:3])
    for i, vector in enumerate(together):
        assert vector @ references[i % 3] > 0.96


def test_rotation_respects_impressions_filters_and_freshness(tmp_path, monkeypatch):
    from sift import ranking

    with database(tmp_path / "rotation") as db:
        n = 65
        basis = np.eye(n + 1, dtype=np.float32)
        vectors = basis[1:].copy()
        vectors[:, 0] = 1
        vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
        topics = [dict(label="Chess", center=basis[0], state="Established")]
        monkeypatch.setattr(
            ranking,
            "load",
            lambda db: {
                "version": "lite",
                "vectors": {str(i): v for i, v in enumerate(vectors)},
            },
        )
        monkeypatch.setattr(ranking, "adapted", lambda db, data: topics)
        db.execute("""INSERT INTO preferences VALUES(1,'{"exploration":0}')""")
        db.executemany(
            "INSERT INTO candidates VALUES(?,?,?,'independent',NULL,'en')",
            [(str(i), f"Chess game {i}", f"Studio {i}") for i in range(n)],
        )
        # A cluster alone cannot establish a Home interest.
        for day in (1, 2):
            db.execute(
                "INSERT INTO videos VALUES(?,?,'Chess school')",
                (f"watched{day}", f"Chess lesson {day}"),
            )
            db.execute(
                "INSERT INTO events VALUES(?,datetime('now',?))",
                (f"watched{day}", f"-{day} days"),
            )
        for i in range(60):
            db.execute(
                "INSERT INTO videos VALUES(?, 'Chess lesson', ?)",
                (f"known{i}", f"Studio {i}"),
            )
            db.execute(
                "INSERT INTO events VALUES(?,datetime('now','-2 days'))", (f"known{i}",)
            )
        db.execute("INSERT INTO videos VALUES('60','Game','Studio 60')")
        db.execute("INSERT INTO checks(video,status) VALUES('61','unavailable')")
        for i, k in enumerate(["watched", "reject", "block"], 62):
            db.execute(
                "INSERT INTO actions(video,title,creator,kind) VALUES(?,'test',?,?)",
                (str(i), f"Studio {i}", k),
            )
        last = set()
        seen = set()
        for step in range(16):
            assert ranking.refresh(db, rotate=True) == 15
            picks = ranking.available(db, True)
            ids = {int(p["id"]) for p in picks}
            assert len(ids) == 15 and not ids.intersection(last)
            assert all(i < 60 for i in ids)
            if step < 4:
                assert not ids.intersection(seen)
            assert sum(p["returning_pick"] for p in picks) == (15 if step >= 4 else 0)
            last = ids
            seen.update(ids)
        assert len(seen) == 60
        db.execute("""UPDATE preferences SET payload='{"exploration":100}'""")
        assert ranking.refresh(db, rotate=True) == 0
        assert {int(p["id"]) for p in ranking.available(db, True)} == last
