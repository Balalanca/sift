from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from sift.api import HOST, ORIGIN, create_app


@pytest.fixture
def client(tmp_path):
    with TestClient(create_app(tmp_path / "s"), base_url=f"http://{HOST}") as c:
        assert c.get("/health").status_code == 200
        assert c.post("/session").status_code == 403
        c.headers["origin"] = ORIGIN
        assert c.post("/state").status_code == 401
        c.headers["authorization"] = "Bearer " + c.post("/session").json()["token"]
        assert c.post("/state", headers={"host": "evil.test"}).status_code == 403
        yield c


def test_workflow(client):
    post = client.post
    assert post("/import", files={"file": ("a.json", b"{}")}).status_code == 400
    data = (Path(__file__).parents[2] / "fixtures/synthetic/views.json").read_bytes()
    assert post("/import", files={"file": ("a.json", data)}).json()["added"] == 10

    def state():
        return post("/state").json()

    feed = state()["feed"]
    assert len(feed) == 15 and feed == state()["feed"]
    assert post("/refresh").json()["added"] == 0
    video = feed[0]

    def act(kind):
        assert (
            post("/action", json=dict(video, kind=kind, source="popup")).status_code
            == 200
        )

    act("worth")
    assert state()["liked"] == [video["id"]]
    act("undo")
    assert not state()["liked"]
    act("save")
    act("save")
    assert len(state()["saved"]) == 1
    act("watched")
    assert not state()["saved"]
    act("undo")
    assert len(state()["saved"]) == 1
    act("reject")
    assert state()["outcomes"] == [{"kind": "reject", "total": 1}]
    assert state()["last_actions"][0]["kind"] == "reject"
    assert post(
        "/action", json=dict(video, kind="undo", expected="save", source="popup")
    ).json() == {"changed": False}
    assert video not in state()["feed"]
    act("undo")
    assert video in state()["feed"]
    act("block")
    assert video not in state()["feed"]
    act("more")
    act("unblock")
    assert video in state()["feed"]
    assert len(post("/export").json()["events"]) == 10
    post("/delete")
    assert state()["stats"]["events"] == 0 and not state()["feed"]


def test_filters(client):
    post = client.post
    assert post("/refresh").is_success
    items = [
        dict(
            id=f"example000{i}",
            title=f"How to play chess {i}",
            creator="A",
            seconds=240,
        )
        for i in range(2)
    ]
    items.append(
        dict(id="example0002", title="How to play chess", creator="B", seconds=30)
    )
    assert post("/catalogue", json=items).status_code == 200
    assert post("/settings", json={"languages": "de"}).status_code == 422
    assert post("/settings", json={"shorts": False, "exploration": 100}).is_success
    assert post("/refresh").json()["added"] > 0
    feed = post("/state").json()["feed"]
    assert sum(v["creator"] == "A" for v in feed) == 1
    assert all(v["creator"] != "B" for v in feed)
    assert post("/settings", json={"exploration": 300}).status_code == 422


def test_thumbnail_preference(client):
    assert client.post("/state").json()["settings"]["thumbnails"]
    assert client.post("/settings", json={"thumbnails": False}).is_success
    assert not client.post("/state").json()["settings"]["thumbnails"]


def test_reimport_reuses_model_but_updates_changed_metadata(client, monkeypatch):
    from sift import api

    original = api.rebuild
    calls = []

    def track(*args, **kwargs):
        calls.append(True)
        return original(*args, **kwargs)

    monkeypatch.setattr(api, "rebuild", track)
    data = (Path(__file__).parents[2] / "fixtures/synthetic/views.json").read_bytes()

    def upload(contents):
        result = client.post("/import", files={"file": ("a.json", contents)})
        assert result.is_success
        return result.json()["added"]

    assert upload(data) == 10
    assert upload(data) == 0
    assert len(calls) == 1
    assert upload(data.replace(b"Ocean reef coral", b"Revised ocean title")) == 0
    assert len(calls) == 2
    assert "Revised ocean title" in client.post("/export").text
    assert client.post("/state").json()["stats"]["events"] == 10


def test_refresh_picks_reuses_catalogue_then_reports_cooldown(client, monkeypatch):
    from sift import api

    post = client.post
    items = [
        dict(
            id=f"example00{i:02}",
            title=title,
            creator=f"Club {i}",
            language="en",
        )
        for i, title in enumerate(
            [
                "Pottery glazing",
                "Jazz improvisation",
                "Medieval castles",
                "How dolphins swim",
                "Atmospheric optics",
                "Bread recipes",
                "The space race",
                "Ancient Roman roads",
                "Violin tuning",
                "Solar panels",
                "Knitting socks",
                "Folding paper cranes",
                "Car repairs",
                "Garden design",
                "Learning Spanish",
            ]
        )
    ]
    assert post("/catalogue", json=items).json()["added"] == 15
    calls = []

    def lookup(db, search, client, progress):
        calls.append(search.personal)
        db.execute(
            "INSERT INTO candidates VALUES('extra000000','Chess puzzle','Puzzles','community',NULL,'en')"
        )
        return dict(found=1, issues=["YouTube metadata"])

    monkeypatch.setattr(api, "discover", lookup)

    def refill():
        return post("/discover", json={"personal": True})

    assert refill().json() == {"added": 15, "local": True}
    assert not calls
    assert post("/state").json()["remaining"] == 8
    assert refill().json()["added"] == 1
    state = post("/state").json()
    assert state["remaining"] == 7 and 0 < state["cooldown"] <= 20
    assert len(state["feed"]) == 1
    assert state["feed"][0]["id"] == "extra000000"
    assert refill().status_code == 429
    assert calls == [True]
    assert post("/state").json()["feed"] == state["feed"]


def test_focused_picks_respect_hidden_subjects_and_leave_feed_intact(
    client, tmp_path, monkeypatch
):
    from sift import api
    from sift.db import database

    monkeypatch.setattr(
        api,
        "public_profile",
        lambda db: dict(
            atlas=[dict(label="Chess", strength=3, support=3, children=[])]
        ),
    )
    with database(tmp_path / "s") as db:
        db.executemany(
            "INSERT INTO candidates VALUES(?,?,?,'channel',500,'en')",
            [
                ("one", "Chess tactics", "Studio"),
                ("two", "Chess endgames", "Studio"),
                ("three", "Chess and more", "Blocked"),
                ("four", "Cooking pasta", "Food"),
            ],
        )
        db.execute(
            "INSERT INTO actions(video,title,creator,kind) VALUES('video','Old title','Blocked','block')"
        )
    assert client.post("/focus", json={"key": "Invalid"}).status_code == 400
    assert len(client.post("/focus", json={"key": "Chess"}).json()["feed"]) == 1
    assert client.post("/settings", json={"weights": {"Chess": -2}}).status_code == 200
    assert not client.post("/focus", json={"key": "Chess"}).json()["feed"]
    with database(tmp_path / "s") as db:
        assert not db.execute("SELECT 1 FROM impressions").fetchone()


def test_first_view_prepares_once_without_recording_impressions(client, monkeypatch):
    from sift import api

    calls = []
    original = api.public_profile
    monkeypatch.setattr(
        api, "public_profile", lambda db: {**original(db), "version": api.NEURAL}
    )
    monkeypatch.setattr(api.NextPage, "prepare", lambda self: calls.append(1))
    assert client.post("/state").status_code == 200
    assert not calls
    assert (
        client.post(
            "/catalogue",
            json=[
                {
                    "id": "abcdefghijk",
                    "title": "A pottery demonstration",
                    "creator": "Studio",
                    "language": "en",
                }
            ],
        ).status_code
        == 200
    )
    assert client.get("/health").status_code == 200
    assert not calls
    for _ in range(2):
        result = client.post("/state").json()
        assert result["metrics"]["impressions"] == 0
    assert calls == [1]
