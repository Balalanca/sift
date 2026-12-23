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
