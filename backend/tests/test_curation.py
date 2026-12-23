from sift import next_page
from sift.curation import controls, organize
from sift.db import database
from sift.next_page import NextPage


def fixtures():
    return [
        dict(
            label="Chess",
            strength=5,
            support=7,
            videos=6,
            children=[dict(label="Openings", strength=2, support=3, videos=2)],
        ),
        dict(label="Jazz", strength=4, support=6, videos=4, children=[]),
    ]


def test_corrections_are_reversible_and_keep_weights():
    original = fixtures()
    merged = organize(original, {}, {"Chess": "Jazz"})
    assert len(merged) == 1 and merged[0]["support"] == 13
    assert merged[0]["children"][0]["key"] == "Chess"
    split = organize(original, {}, {"Chess/Openings": "top"})
    assert len(split) == 3 and sum(t["strength"] for t in split) == 9
    assert len(organize(original, {"Jazz": -2}, {})) == 1
    assert original == fixtures()
    rows = [
        dict(title="Chess openings and defense", creator="A"),
        dict(title="Modern jazz", creator="B"),
    ]
    assert len(controls(rows, {}, original, {"Chess": "Jazz"}, "Jazz")) == 2
    assert not controls(rows, {}, original, {"Chess/Openings": "top"}, "Chess")
    assert len(controls(rows, {"Chess": -2}, original, {})) == 1
    assert (
        controls(rows, {"Chess/Openings": 1}, original, {}, "Chess")[0]["preference"]
        == 1
    )


def test_next_page_consumed_once_and_invalidated_by_feedback(tmp_path, monkeypatch):
    path = tmp_path / "p"
    page = NextPage(path)
    with database(path) as db:
        db.executemany(
            "INSERT INTO candidates VALUES(?,?,?,'channel',500,'en')",
            [(str(i), f"Title {i}", f"Studio {i}") for i in range(15)],
        )

    def mock(db, rotate, offline, memo):
        assert rotate and offline
        db.executemany(
            "INSERT INTO impressions(batch,video,reason) VALUES(1,?,'ok')",
            [(str(i),) for i in range(15)],
        )
        return 15

    monkeypatch.setattr(next_page, "refresh", mock)
    page.prepare()
    with database(path) as db:
        assert db.execute("SELECT count(*) FROM impressions").fetchone()[0] == 0
        db.execute(
            "INSERT INTO actions(video,title,creator,kind) VALUES('outside','Another title','Another studio','reject')"
        )
    with database(path) as db:
        db.execute("BEGIN IMMEDIATE")
        assert page.take(db) == 0
    page.prepare()
    with database(path) as db:
        db.execute("BEGIN IMMEDIATE")
        assert page.take(db) == 15
        assert page.take(db) == 0
        assert db.execute("SELECT count(*) FROM impressions").fetchone()[0] == 15


def test_no_speculative_online_audio(tmp_path, monkeypatch):
    path = tmp_path / "p"
    with database(path) as db:
        db.execute(
            "INSERT INTO preferences VALUES(1,?)",
            ('{"audio_check":true,"exploration":100}',),
        )

    def fail(*args, **kwargs):
        raise AssertionError("Unexpected speculative refresh")

    monkeypatch.setattr(next_page, "refresh", fail)
    page = NextPage(path)
    page.prepare()
    assert page.pending is None


def test_verified_buffer_cannot_contact_gateway(tmp_path, monkeypatch):
    from sift import ranking
    from sift.gateway import AudioGate

    path = tmp_path / "audio"
    with database(path) as db:
        db.execute(
            "INSERT INTO preferences VALUES(1,?)",
            ('{"audio_check":true,"exploration":100}',),
        )
        db.executemany(
            "INSERT INTO public_cache VALUES(?, 'en',unixepoch()+900)",
            [(f"audio:{i:011}",) for i in range(16)],
        )
        db.execute(
            "INSERT INTO public_cache VALUES('audio:almostgone1','en',unixepoch()+60)"
        )

    def fail(*args):
        raise AssertionError("Unexpected gateway request")

    def check(db, *, rotate, window, gate, memo):
        assert rotate and gate.failed
        assert "almostgone1" not in gate.labels
        assert len(gate.labels) == 16
        assert not gate.eligible(
            [dict(id="abcdefghijk", title="Football in the rain", creator="Rain")]
        )
        return 0

    monkeypatch.setattr(AudioGate, "check", fail)
    monkeypatch.setattr(ranking, "_refresh", check)
    NextPage(path).prepare()


def test_real_local_rotation_keeps_pending_page_private(tmp_path, monkeypatch):
    from sift import ranking

    path = tmp_path / "local"
    monkeypatch.setattr(ranking, "load", lambda db: {"version": "lite", "vectors": {}})
    monkeypatch.setattr(ranking, "adapted", lambda db, data: [])
    page = NextPage(path)
    with database(path) as db:
        db.execute("INSERT INTO preferences VALUES(1,?)", ('{"exploration":100}',))
        db.executemany(
            "INSERT INTO candidates VALUES(?,?,?,'channel',500,'en')",
            [(str(i), f"Title {i}", f"Studio {i}") for i in range(60)],
        )
        assert ranking.refresh(db, rotate=True) == 15
        first = {v["id"] for v in ranking.available(db, True)}
    page.prepare()
    with database(path) as db:
        db.execute("BEGIN IMMEDIATE")
        ranking.seed(db)
        assert {v["id"] for v in ranking.available(db, True)} == first
        assert page.take(db) == 15
        second = {v["id"] for v in ranking.available(db, True)}
        assert len(second) == 15 and not first.intersection(second)
    page.prepare()
    page.clear()
    with database(path) as db:
        assert page.take(db) == 0


def test_twenty_cached_english_pages_without_lookup(tmp_path, monkeypatch):
    from time import perf_counter

    from sift import ranking
    from sift.gateway import AudioGate

    path = tmp_path / "buffer"
    monkeypatch.setattr(ranking, "load", lambda db: {"version": "lite", "vectors": {}})
    monkeypatch.setattr(ranking, "adapted", lambda db, data: [])

    def fail(*args):
        raise AssertionError("Unexpected lookup")

    monkeypatch.setattr(AudioGate, "check", fail)
    page = NextPage(path)
    with database(path) as db:
        db.execute(
            "INSERT INTO preferences VALUES(1,?)",
            ('{"exploration":100,"audio_check":true}',),
        )
        db.executemany(
            "INSERT INTO candidates VALUES(?,?,?,'channel',500,'en')",
            [
                (f"{i:011}", f"Pottery techniques in studio {i}", f"Studio {i}")
                for i in range(2200)
            ],
        )
        db.executemany(
            "INSERT INTO public_cache VALUES(?, 'en',unixepoch()+900)",
            [(f"audio:{i:011}",) for i in range(300)],
        )
    latencies = []
    seen = set()
    for _ in range(20):
        page.prepare()
        start = perf_counter()
        with database(path) as db:
            db.execute("BEGIN IMMEDIATE")
            assert page.take(db) == 15
            ids = {v["id"] for v in ranking.available(db, True)}
        latencies.append(perf_counter() - start)
        assert len(ids) == 15 and not seen.intersection(ids)
        seen.update(ids)
    assert seen == {f"{i:011}" for i in range(300)}
    print("Maximum prepared page transaction (ms)", round(1000 * max(latencies), 2))
