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
    assert post("/settings", json={"shorts": False}).is_success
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
