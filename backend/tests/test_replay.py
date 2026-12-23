import numpy as np

from sift import concepts, encoder
from sift.communities import decorate
from sift.db import database
from sift.evaluation import replay


def test_local_graph(tmp_path, monkeypatch):
    path = tmp_path / "words.db"
    monkeypatch.setattr(concepts, "GRAPH", path)
    assert concepts.expand("pottery") == []
    with database(path) as db:
        db.executescript("""CREATE TABLE names(label TEXT,id INTEGER);
 CREATE TABLE concepts(id INTEGER,label TEXT);
 CREATE TABLE edges(source INTEGER,target INTEGER,relation TEXT);
 INSERT INTO names VALUES ('pottery',1);
 INSERT INTO concepts VALUES (1,'pottery'),(2,'porcelain'),(3,'ceramics'),(4,'stoneware');
 INSERT INTO edges VALUES (1,2,'~'),(1,3,'@'),(3,4,'~');""")
    assert concepts.expand(" POTTERY ") == ["porcelain", "ceramics", "stoneware"]
    assert not concepts.expand("absent")


def test_family_links():
    topics = decorate(
        [
            dict(label=k, center=v, strength=1)
            for k, v in zip(
                ["bowls", "cups", "skiing"], [[1, 0], [0.99, 0.1], [0, 1]], strict=True
            )
        ],
        True,
    )
    assert topics[0]["links"] == [1] and topics[0]["familySize"] == 2
    assert topics[0]["community"] == topics[1]["community"] != topics[2]["community"]
    assert not topics[2]["links"]


def test_replay_preserves_time_boundary(tmp_path, monkeypatch):
    calls = []

    def vectors(db, text):
        calls.append(text)
        return np.array([[1.0, 0.0] if "known" in t else [0.0, 1.0] for t in text])

    monkeypatch.setattr(encoder, "installed", lambda: True)
    monkeypatch.setattr(encoder, "cached", vectors)
    with database(tmp_path / "data") as db:
        assert "message" in replay(db)
        for i in range(50):
            db.execute(
                "INSERT INTO videos VALUES (?,?,?)",
                (str(i), "known" if i < 40 else "private future title", "creator"),
            )
            db.execute(
                "INSERT INTO events VALUES (?,?)", (str(i), f"2024-01-01T10:{i:02}:00Z")
            )
        for i in range(38, 70):
            db.execute(
                "INSERT INTO candidates VALUES (?,?,?,'independent',NULL,'')",
                (str(i), "known" if i < 50 else "other", "creator"),
            )
        out = replay(db)
        assert len(calls[0]) == 40 and set(calls[0]) == {"known"}
        assert out["size"] == 30 and out["matched"] == out["held"] == 10
        assert out["expected"] == 0.5 and out["multiple"] == out["single"] == 1
        assert not db.execute("SELECT * FROM impressions").fetchall()
