import json

import httpx
import pytest

from sift import gateway, supply, uploads
from sift.db import database

CHANNEL = "UC" + "x" * 22


def seed(db, monkeypatch):
    monkeypatch.setattr(supply, "active", lambda db: True)
    monkeypatch.setattr(supply, "prepared_vectors", lambda titles: [])
    monkeypatch.setattr(gateway, "registration", lambda db, client: "test")
    monkeypatch.setattr(uploads, "recurring", lambda db: {CHANNEL: (9, 7, 1)})
    db.execute(
        "INSERT INTO preferences VALUES(1,?)",
        (
            json.dumps(
                dict(
                    creator_feeds=True,
                    replenish=True,
                    older_uploads=True,
                    exploration=50,
                )
            ),
        ),
    )


def test_upload_page_isolated_and_expires(tmp_path, monkeypatch):
    path = tmp_path / "local"
    calls = []

    def handler(req):
        calls.append(json.loads(req.content))
        return httpx.Response(
            200,
            json={
                "videos": [
                    {
                        "id": "abcdefghijk",
                        "title": "How to make a pottery wheel",
                        "creator": "Ceramics",
                        "seconds": 300,
                    },
                    {
                        "id": "12345678901",
                        "title": "How to throw a bowl",
                        "creator": "Ceramics",
                        "seconds": 40,
                    },
                ],
                "next": "cursor",
            },
        )

    with (
        database(path) as db,
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
    ):
        assert uploads.advance(db, client) == 0
        seed(db, monkeypatch)
        assert uploads.advance(db, client) == 1
        assert uploads.advance(db, client) == 0
        assert calls == [{"uploads": {"channel": CHANNEL, "page": ""}}]
        db.execute("UPDATE public_cache SET expires=unixepoch()-1")
        assert uploads.advance(db, client) == 0
        assert calls[-1] == {"uploads": {"channel": CHANNEL, "page": "cursor"}}
        assert db.execute("SELECT COUNT(*) FROM candidates").fetchone()[0] == 1
        db.execute("UPDATE origin SET created=datetime('now','-29 days')")
        db.execute("INSERT INTO impressions(batch,video) VALUES(1,'abcdefghijk')")
    with database(path) as db:
        for table in ("impressions", "origin", "creator_links", "candidates"):
            assert not db.execute("SELECT 1 FROM " + table).fetchone()


@pytest.mark.parametrize(
    "setting",
    [
        {"creator_feeds": False},
        {"replenish": False},
        {"older_uploads": False},
        {"exploration": 100},
    ],
)
def test_no_unauthorized_requests(tmp_path, monkeypatch, setting):
    with (
        database(tmp_path / "db") as db,
        httpx.Client(
            transport=httpx.MockTransport(
                lambda req: pytest.fail("unexpected network request")
            )
        ) as client,
    ):
        seed(db, monkeypatch)
        values = json.loads(db.execute("SELECT payload FROM preferences").fetchone()[0])
        db.execute("UPDATE preferences SET payload=?", (json.dumps(values | setting),))
        assert not uploads.advance(db, client)


def test_quota_and_consent_revocation(tmp_path, monkeypatch):
    calls = []

    def handler(req):
        calls.append(req)
        return httpx.Response(429)

    with (
        database(tmp_path / "db") as db,
        httpx.Client(transport=httpx.MockTransport(handler)) as client,
    ):
        seed(db, monkeypatch)
        assert not uploads.advance(db, client)
        assert not uploads.advance(db, client)
        assert len(calls) == 1
        db.execute("DELETE FROM public_cache")

        def revoke(req):
            db.execute("DELETE FROM preferences")
            db.commit()
            return httpx.Response(
                200,
                json={
                    "videos": [
                        {
                            "id": "abcdefghijk",
                            "title": "How to build a pottery wheel",
                            "creator": "Ceramics",
                            "seconds": 400,
                        }
                    ],
                    "next": "",
                },
            )

        with httpx.Client(transport=httpx.MockTransport(revoke)) as other:
            assert not uploads.advance(db, other)
        assert not db.execute("SELECT 1 FROM candidates").fetchone()
