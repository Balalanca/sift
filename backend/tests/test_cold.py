"""Cold refresh behavior and parity with the training-time implementations."""

import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
from sklearn.cluster import AgglomerativeClustering
from sklearn.feature_extraction.text import (
    ENGLISH_STOP_WORDS,
    CountVectorizer,
    TfidfVectorizer,
)
from sklearn.preprocessing import normalize

from sift import encoder, ranking, topics
from sift.communities import average_groups
from sift.db import database
from sift.lexical import matrix
from sift.stop_words import ENGLISH_STOP_WORDS as LOCAL_WORDS


@pytest.mark.parametrize("mode", ["series", "feedback", "novelty"])
def test_sparse_similarity(mode):
    titles = [
        "Glazing pots: two techniques!",
        "Glazing   pots",
        "the an A I",
        "Café glazing #1",
        "Z",
        "",
        "POTS pots pots",
        "Z. Z. Z.",
        "與 MUSIC",
    ]
    assert LOCAL_WORDS == ENGLISH_STOP_WORDS
    if mode == "series":
        expected = TfidfVectorizer(
            ngram_range=(1, 2),
            stop_words="english",
            sublinear_tf=True,
            max_features=30000,
        ).fit_transform(titles)
    elif mode == "feedback":
        expected = TfidfVectorizer(
            analyzer="char_wb", ngram_range=(2, 4), max_features=10000
        ).fit_transform(titles)
    else:
        expected = normalize(
            CountVectorizer(analyzer="char_wb", ngram_range=(3, 4)).fit_transform(
                titles
            )
        )
    actual = matrix(titles, mode)
    np.testing.assert_allclose(
        (actual @ actual.T).toarray(), (expected @ expected.T).toarray(), atol=1e-10
    )
    assert matrix(["", ""], mode).shape == (2, 0)


@pytest.mark.parametrize("cut", [0.69, 0.86])
def test_bounded_average_linkage(cut):
    for n in (2, 7, 40, 160):
        values = np.random.default_rng(n).random((n, n))
        dist = (values + values.T) / 2
        np.fill_diagonal(dist, 0)
        expected = AgglomerativeClustering(
            metric="precomputed",
            linkage="average",
            n_clusters=None,
            distance_threshold=cut,
        ).fit_predict(dist)
        actual = average_groups(dist, cut)
        np.testing.assert_array_equal(
            actual[:, None] == actual, expected[:, None] == expected
        )
    assert len(set(average_groups([[0, cut], [cut, 0]], cut))) == 2


def test_catalogue_screening_persists(tmp_path, monkeypatch):
    path = tmp_path / "profile"
    calls = []

    def screen(title):
        calls.append(title)
        return title == "Undeclared title"

    monkeypatch.setattr(topics, "english", screen)
    with database(path) as db:
        db.executemany(
            "INSERT INTO candidates VALUES(?,?, 'Studio','channel',300,?)",
            [
                ("pass", "Undeclared title", ""),
                ("unknown", "UN TITRE EN FRANCAIS", "en"),
                ("declared", "Pottery lesson", "en-GB"),
                ("foreign", "Pottery lesson", "fr"),
            ],
        )
    for _ in range(2):
        with database(path) as db:
            assert {r["id"] for r in ranking.available(db)} == {"pass", "declared"}
            assert not db.in_transaction
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM title_language")
            ranking.available(db)
            assert db.in_transaction
            db.rollback()
    assert sorted(calls) == sorted(["UN TITRE EN FRANCAIS", "Undeclared title"] * 3)


def test_cold_refresh_avoids_training_stack(tmp_path):
    script = """
import sys
from pathlib import Path
from sift.db import database
from sift import ranking
from sift.lexical import matrix
from sift.home import phrases
from sift.communities import decorate
with database(Path(sys.argv[1])) as db:
    db.execute("INSERT INTO candidates VALUES('abc','A chess game','School','channel',300,'en')")
    ranking.load=lambda db:{"version":"lite","vectors":{}}
    ranking.adapted=lambda db,data:[]
    assert ranking.refresh(db,rotate=True,offline=True)==1
    assert phrases('Chess school')
    matrix(['example','another'],'feedback')
    decorate([dict(center=c,label='t',strength=1) for c in [[1,0],[0,1]]],True)
    assert not {'sklearn','onnxruntime','langid','scipy.cluster'}.intersection(sys.modules)
"""
    subprocess.run(
        [sys.executable, "-c", script, str(tmp_path / "db")],
        check=True,
        cwd=Path(__file__).resolve().parents[1],
        timeout=45,
    )


def test_valid_vector_needs_no_runtime(tmp_path, monkeypatch):
    from hashlib import sha256

    monkeypatch.setattr(encoder, "runtime", lambda: pytest.fail("unnecessary session"))
    with database(tmp_path / "db") as db:
        key = sha256((encoder.REVISION + "title").encode()).hexdigest()
        vector = np.eye(1, 384, dtype="<f4")
        db.execute("INSERT INTO embeddings VALUES(?,?)", (key, vector.tobytes()))
        np.testing.assert_array_equal(encoder.cached(db, ["title"]), vector)


def test_pending_page_replaced_after_profile_change(tmp_path, monkeypatch):
    from sift import next_page

    path = tmp_path / "cache"
    with database(path) as db:
        db.executemany(
            "INSERT INTO candidates VALUES(?,?,?,'channel',500,'en')",
            [(str(i), f"Studio work {i}", f"Studio {i}") for i in range(15)],
        )
    calls = []

    def draft(db, **kwargs):
        calls.append(1)
        db.executemany(
            "INSERT INTO impressions(batch,video,reason) VALUES(1,?,?)",
            [(str(i), str(len(calls))) for i in range(15)],
        )
        return 15

    monkeypatch.setattr(next_page, "refresh", draft)
    page = next_page.NextPage(path)
    page.prepare()
    page.prepare()
    assert len(calls) == 1
    with database(path) as db:
        db.execute("INSERT INTO preferences VALUES(1,'{}')")
    page.prepare()
    assert len(calls) == 2
    with database(path) as db:
        db.execute("BEGIN IMMEDIATE")
        assert page.take(db) == 15
        assert (
            db.execute("SELECT count(*) FROM impressions WHERE reason='2'").fetchone()[
                0
            ]
            == 15
        )
