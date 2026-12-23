import random

import httpx
import pytest

from sift.db import database
from sift.discovery import MAX_RUNS, Public, Search, discover, graph_terms, reserve
from sift.ranking import available


def test_graph_cache(tmp_path):
    calls = []

    def serve(request):
        calls.append(request)
        if request.url.host == "en.wikipedia.org":
            return httpx.Response(
                200,
                json={
                    "query": {
                        "pages": [
                            {
                                "links": [{"ns": 0, "title": "Glaze"}],
                                "pageprops": {"wikibase_item": "Q1"},
                            }
                        ]
                    }
                },
            )
        if request.url.params["props"] == "claims":
            return httpx.Response(
                200,
                json={
                    "entities": {
                        "Q1": {
                            "claims": {
                                "P279": [
                                    {
                                        "mainsnak": {
                                            "datavalue": {"value": {"id": "Q22"}}
                                        }
                                    }
                                ]
                            }
                        }
                    }
                },
            )
        return httpx.Response(
            200, json={"entities": {"Q22": {"labels": {"en": {"value": "Ceramics"}}}}}
        )

    with (
        database(tmp_path / "s") as db,
        httpx.Client(transport=httpx.MockTransport(serve)) as client,
    ):
        public = Public(client, db)
        assert graph_terms(public, "Pottery") == ["Ceramics", "Glaze"]
        public.persist()
        assert graph_terms(public, "Pottery") == ["Ceramics", "Glaze"]
        assert len(calls) == public.hits == 3


def test_discovery_degrades(tmp_path):
    calls = []

    def serve(request):
        calls.append(str(request.url))
        if request.url.host == "en.wikipedia.org":
            return httpx.Response(403)
        if request.url.host == "hn.algolia.com":
            return httpx.Response(
                200,
                json={
                    "hits": [
                        dict(
                            title="Test link",
                            url="https://youtu.be/abcdefghijk",
                            objectID="1",
                        ),
                        dict(
                            title="Bad link",
                            url="https://evil.example/12345678901",
                            objectID="42",
                        ),
                        dict(
                            title="Missing",
                            url="https://youtu.be/00000000000",
                            objectID="3",
                        ),
                    ]
                },
            )
        if "00000000000" in str(request.url):
            return httpx.Response(404)
        return httpx.Response(200, json={"author_name": "Example"})

    with (
        database(tmp_path / "s") as db,
        httpx.Client(transport=httpx.MockTransport(serve)) as client,
    ):
        db.execute(
            "INSERT INTO videos VALUES('privateonly','PrivateTitle','PrivateCreator')"
        )
        result = discover(
            db,
            Search(topic="pottery", graph=True),
            client,
            lambda _: None,
            random.Random(1),
        )
        assert result["found"] == 1 and "Wikipedia" in result["issues"]
        assert available(db)[0]["creator"] == "Example"
        assert not any("private" in url.lower() or "evil" in url for url in calls)
        assert (
            discover(
                db, Search(topic="pottery"), client, lambda _: None, random.Random(1)
            )["found"]
            == 0
        )
        db.execute("UPDATE origin SET created=datetime('now','-29 days')")
        assert not available(db)


def test_reservations(tmp_path):
    with database(tmp_path / "s") as db:
        reserve(db)
        with pytest.raises(ValueError):
            reserve(db)
        db.execute("UPDATE usage SET attempts=?,last=0", (MAX_RUNS,))
        db.commit()
        with pytest.raises(ValueError):
            reserve(db)
        db.execute("UPDATE usage SET day='1999-01-01'")
        db.commit()
        reserve(db)
        assert db.execute("select attempts from usage").fetchone()[0] == 1


def test_catalogue_expansion_after_exhaustion(tmp_path):
    pages = []
    checked = []

    def serve(request):
        if request.url.host == "hn.algolia.com":
            params = request.url.params
            page = int(params["page"])
            if params["query"] != "youtube.com pottery":
                return httpx.Response(200, json={"hits": []})
            pages.append(page)
            # Known IDs on page one, duplicates on page two and a full page of fresh work.
            start = [0, 0, 20][page]
            hits = [
                dict(
                    title=f"Pottery lesson {i}",
                    url=f"https://youtu.be/v{i:010d}",
                    objectID=str(i),
                )
                for i in range(start, start + 20)
            ]
            return httpx.Response(200, json={"nbPages": 99, "hits": hits})
        vid = request.url.params["url"].split("=")[-1]
        checked.append(vid)
        return httpx.Response(200, json={"author_name": "Studio " + vid})

    with (
        database(tmp_path / "profile") as db,
        httpx.Client(transport=httpx.MockTransport(serve)) as client,
    ):
        for i in range(20):
            db.execute(
                "INSERT INTO candidates VALUES(?,?,?,'independent',NULL,'')",
                (f"v{i:010d}", f"Known {i}", f"Artist {i}"),
            )
        result = discover(
            db, Search(topic="pottery"), client, lambda _: None, random.Random(1)
        )
        assert pages == [0, 1, 2]
        assert result["found"] == len(set(checked)) == 18
        assert result["requests"] == 22
        assert all(int(v[1:]) >= 20 for v in checked)
        assert db.execute("SELECT COUNT(*) FROM origin").fetchone()[0] == 18
        assert (
            discover(
                db, Search(topic="pottery"), client, lambda _: None, random.Random(1)
            )["found"]
            == 2
        )
        assert pages == [0, 1, 2]


def test_personal_shortlist_keeps_history_off_network(tmp_path, monkeypatch):
    from sift import model

    sent = []

    def serve(request):
        sent.append(str(request.url))
        if request.url.host == "hn.algolia.com":
            return httpx.Response(
                200,
                json={
                    "hits": [
                        {
                            "title": title,
                            "url": "https://www.youtube.com/watch?v=" + vid,
                            "objectID": str(i + 1),
                        }
                        for i, (vid, title) in enumerate(
                            [
                                ("aaaaaaaaaaa", "Antarctic expeditions"),
                                ("bbbbbbbbbbb", "Pottery wheel techniques"),
                            ]
                        )
                    ]
                },
            )
        return httpx.Response(200, json={"author_name": "Example"})

    monkeypatch.setattr(
        model,
        "load",
        lambda db: {
            "version": model.VERSION,
            "interests": [
                dict(label="pottery", support=12, strength=3, state="Established")
            ],
        },
    )
    with (
        database(tmp_path / "personal.db") as db,
        httpx.Client(transport=httpx.MockTransport(serve)) as client,
    ):
        db.execute(
            "INSERT INTO videos VALUES('ccccccccccc','Private pottery lesson','Private Creator')"
        )
        result = discover(
            db,
            Search(personal=True, topic="Private", graph=True),
            client,
            lambda _: None,
        )
        assert result["found"] == 2
        assert all(
            "pottery" not in url.lower()
            and "private" not in url.lower()
            and "ccccccccccc" not in url
            for url in sent
        )
        assert "bbbbbbbbbbb" in next(url for url in sent if "oembed" in url)


def test_partial_refill_preserves_eligible_picks_without_counting_twice(tmp_path):
    with database(tmp_path / "partial") as db:
        for i, creator in enumerate(["One", "Two", "Three", "Two", "Four"]):
            db.execute(
                "INSERT INTO candidates VALUES(?,?,?,'community',NULL,'en')",
                (str(i), "Chess lesson", creator),
            )
            db.execute(
                "INSERT INTO impressions(batch,video,reason) VALUES(?,?,'r')",
                (1 if i < 3 else 2, str(i)),
            )
        db.execute("INSERT INTO actions(video,kind) VALUES('2','reject')")
        assert [c["id"] for c in available(db, True)] == ["3", "4", "0"]
        assert not available(db)
    with database(tmp_path / "partial") as db:
        assert [c["latest"] for c in available(db, True)] == [1, 1, 0]
        assert db.execute("SELECT COUNT(*) FROM impressions").fetchone()[0] == 5


@pytest.mark.parametrize(
    "statuses,expected",
    [([502, 200, 200], 2), ([503, 502, 200], 0), ([429, 200], 0), ([403, 200], 0)],
)
def test_verification_backoff(tmp_path, statuses, expected):
    from sift.discovery import metadata

    responses = iter(statuses)

    def respond(request):
        return httpx.Response(next(responses), json={"author_name": "Example"})

    with (
        database(tmp_path / "test") as db,
        httpx.Client(transport=httpx.MockTransport(respond)) as client,
    ):
        public = Public(client, db)
        found = [
            metadata(public, str(i) * 11).get("author_name")
            for i in range(len(statuses))
        ]
        assert found.count("Example") == expected
        assert public.calls == (1 if statuses[0] < 500 else 2 if not expected else 3)


def test_refused_video_not_retried_or_marked_unavailable(tmp_path):
    from sift.discovery import metadata

    calls = []

    def respond(request):
        calls.append(request)
        return httpx.Response(403)

    with (
        database(tmp_path / "test") as db,
        httpx.Client(transport=httpx.MockTransport(respond)) as client,
    ):
        public = Public(client, db)
        assert not metadata(public, "aaaaaaaaaaa")
        assert public.disabled
        public.persist()
        following = Public(client, db)
        assert metadata(following, "aaaaaaaaaaa") == {"refused": True}
        assert len(calls) == 1
