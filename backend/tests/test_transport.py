import httpx
from fastapi.testclient import TestClient

from sift import gateway
from sift.api import HOST, ORIGIN, create_app
from sift.db import database
from sift.gateway import search


def test_transport_separates_api_and_training(tmp_path, monkeypatch):
    calls = []

    def serve(request):
        calls.append(request)
        if request.url.path == "/install":
            return httpx.Response(200, json={"token": "a" * 64})
        assert request.headers["Authorization"] == "Bearer " + "a" * 64
        assert request.content == b'{"query":"public topic"}'
        return httpx.Response(
            200,
            json={
                "remaining": 2,
                "videos": [dict(id="abcdefghijk", title="Demo", creator="Studio")],
            },
        )

    monkeypatch.setattr(gateway, "ORIGIN", "https://sift.test.workers.dev")
    path = tmp_path / "test.sqlite"
    with (
        database(path) as db,
        httpx.Client(transport=httpx.MockTransport(serve)) as client,
    ):
        for _ in range(2):
            assert search(db, client, "public topic")["remaining"] == 2
        assert len(calls) == 3
        assert db.execute("SELECT COUNT(*) FROM candidates").fetchone()[0] == 0
    with TestClient(create_app(path), base_url=f"http://{HOST}") as api:
        api.headers["origin"] = ORIGIN
        api.headers["authorization"] = "Bearer " + api.post("/session").json()["token"]
        assert "a" * 64 not in api.post("/export").text
        assert api.post("/delete").is_success
    with database(path) as db:
        assert not db.execute("SELECT * FROM public_cache").fetchall()


def test_v1_migration(tmp_path):
    import sqlite3

    from sift.db import SCHEMA

    file = tmp_path / "profile"
    db = sqlite3.connect(file)
    db.executescript(SCHEMA)
    db.execute("INSERT INTO videos VALUES('abcdefghijk','Example','Artist')")
    db.commit()
    db.close()
    with database(file) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 2
        assert db.execute("SELECT title FROM videos").fetchone()[0] == "Example"
        assert not db.execute("SELECT * FROM embeddings").fetchall()


def test_offline_gateway_and_reuse(tmp_path, monkeypatch):
    monkeypatch.setattr(gateway, "ORIGIN", "")
    path = tmp_path / "profile"
    with TestClient(create_app(path), base_url=f"http://{HOST}") as api:
        api.headers["origin"] = ORIGIN
        api.headers["authorization"] = "Bearer " + api.post("/session").json()["token"]
        assert api.post("/youtube", json={"topic": "pottery"}).status_code == 403
        assert (
            api.post("/youtube", json={"topic": "pottery", "consent": True}).status_code
            == 503
        )
        assert (
            api.post("/discover", json={"topic": "https://bad.example"}).status_code
            == 422
        )
        items = [
            dict(id=f"v{i:010d}", title=f"Route {i}", creator=f"C{i}")
            for i in range(16)
        ]
        assert api.post("/catalogue", json=items).json()["added"] == 16
        assert api.post("/discover", json={}).json()["local"]
        assert api.post("/state").json()["remaining"] == 8


def test_registration_and_search_failures(tmp_path):
    replies = iter(
        [
            httpx.Response(429),
            httpx.Response(200, json={"token": "b" * 64}),
            httpx.Response(429),
            httpx.Response(
                200,
                json={
                    "videos": [
                        {"id": "abcdefghijk", "title": "OK", "creator": "A"},
                        {},
                    ],
                    "remaining": 1,
                },
            ),
            httpx.Response(403),
            httpx.Response(401),
        ]
    )
    import pytest
    from fastapi import HTTPException

    with (
        database(tmp_path / "profile") as db,
        httpx.Client(
            transport=httpx.MockTransport(lambda req: next(replies))
        ) as client,
    ):
        for code, detail in [
            (429, "Registration limit"),
            (429, "Search paused"),
            (503, "unchanged"),
            (403, "disabled"),
            (503, "expired"),
        ]:
            with pytest.raises(HTTPException) as error:
                search(db, client, "pottery")
            assert error.value.status_code == code
            assert detail in error.value.detail
        assert not db.execute("SELECT * FROM public_cache").fetchall()
