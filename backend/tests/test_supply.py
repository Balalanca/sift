import hashlib
import json
from threading import Lock

import httpx
import numpy as np
import pytest

from sift import encoder, ranking, supply
from sift.db import database
from sift.selection import targets

CHANNEL = "UC" + "a" * 22
VID = "abcdefghijk"


def xml(vid=VID, channel=CHANNEL, title="The pottery wheel", route="watch?v="):
    return f"""<feed xmlns:yt="urn:youtube"><entry>
    <yt:videoId>{vid}</yt:videoId><yt:channelId>{channel}</yt:channelId>
    <title>{title}</title><author><name>Test Studio</name></author>
    <link href="https://www.youtube.com/{route}{vid}"/></entry></feed>""".encode()


def test_only_watch_links_from_expected_channel():
    assert supply.parse_feed(xml(), CHANNEL) == [
        (VID, "The pottery wheel", "Test Studio", None)
    ]
    for data in [
        xml(route="shorts/"),
        xml(channel="other"),
        xml(vid="bad"),
        xml(title="The art #shorts"),
    ]:
        assert not supply.parse_feed(data, CHANNEL)
    with pytest.raises(ValueError):
        supply.parse_feed(b"<!DOCTYPE x>" + xml(), CHANNEL)
    with pytest.raises(ValueError):
        supply.catalogue(b"{}")


def test_automatic_supply_opt_in_rotation_and_backoff(tmp_path, monkeypatch):
    path = tmp_path / "stock"
    calls = []
    data = json.dumps(
        dict(
            video_id=VID,
            title="The pottery wheel",
            channel_id=CHANNEL,
            channel_name="Test Studio",
            duration_seconds=300,
            language="en",
        )
    ).encode()
    monkeypatch.setattr(supply, "DIGEST", hashlib.sha256(data).hexdigest())
    monkeypatch.setattr(supply, "active", lambda db: ranking.settings(db).replenish)
    monkeypatch.setattr(encoder, "cached", lambda *a: None)

    def fetch(client, channel=""):
        calls.append(channel)
        if not channel:
            return data
        if channel == CHANNEL:
            return xml("secondvid01")
        raise httpx.TimeoutException("offline")

    monkeypatch.setattr(supply, "fetch", fetch)
    guard = Lock()
    supply.update(path, guard)
    assert not calls
    with database(path) as db:
        db.execute("""INSERT INTO preferences VALUES(1,'{"replenish":true}')""")
    supply.update(path, guard)
    supply.update(path, guard)
    assert calls == [""]
    with database(path) as db:
        db.execute("UPDATE supply SET due=0")
    supply.update(path, guard)
    assert calls == ["", CHANNEL]
    with database(path) as db:
        assert db.execute("SELECT COUNT(*) FROM candidates").fetchone()[0] == 2
        db.execute("UPDATE supply SET due=0")
        db.execute("INSERT INTO channels VALUES(?,0)", ("UC" + "b" * 22,))
    supply.update(path, guard)
    supply.update(path, guard)
    with database(path) as db:
        assert (
            db.execute("SELECT status FROM supply").fetchone()[0] == "Offline or paused"
        )
        assert db.execute("SELECT COUNT(*) FROM candidates").fetchone()[0] == 2
    assert len(calls) == 3


def test_old_impressions_only_release_new_ids_after_twenty_batches(
    tmp_path, monkeypatch
):
    with database(tmp_path / "older") as db:
        db.execute("""INSERT INTO preferences VALUES(1,'{"exploration":100}')""")
        db.executemany(
            "INSERT INTO candidates VALUES(?,?,?,'channel',500,'en')",
            [(str(i), f"Studio work {i}", f"Studio {i}") for i in range(21)],
        )
        db.executemany(
            "INSERT INTO impressions(batch,video) VALUES(?,?)",
            [(i + 1, str(i)) for i in range(21)],
        )
        db.executemany(
            "INSERT INTO candidates VALUES(?,?,?,'channel',500,'en')",
            [
                ("new", "An unseen subject", "Studio 0"),
                ("recent", "Something else", "Studio 1"),
                ("copy", "STUDIO   WORK 2", "Fresh Studio"),
            ],
        )
        monkeypatch.setattr(
            ranking, "load", lambda db: {"version": "lite", "vectors": {}}
        )
        monkeypatch.setattr(ranking, "adapted", lambda db, data: [])
        assert ranking.refresh(db, rotate=True) == 1
        pick = ranking.available(db, True)[0]
        assert pick["id"] == "new" and "Creator shown earlier" in pick["reason"]
        assert not pick["returning_pick"]


def test_every_percentage_at_zero_lookup_allowance(tmp_path, monkeypatch):
    with database(tmp_path / "sliders") as db:
        db.execute("INSERT INTO usage VALUES(date('now'),8,unixepoch())")
        db.execute(
            "INSERT INTO videos VALUES('old','The history of pottery','Old studio')"
        )
        basis = np.eye(161)
        topics = [dict(label="Pottery", center=basis[0], state="Established")]
        monkeypatch.setattr(ranking, "adapted", lambda db, data: topics)
        vectors = {
            str(i): (basis[i + 1] + basis[0]) / np.sqrt(2) if i % 2 else basis[i + 1]
            for i in range(160)
        }
        monkeypatch.setattr(
            ranking, "load", lambda db: {"version": "lite", "vectors": vectors}
        )
        db.executemany(
            "INSERT INTO candidates VALUES(?,?,?,'commons',500,'en')",
            [(str(i), f"The test film {i}", f"Studio {i}") for i in range(160)],
        )
        db.executemany(
            "INSERT INTO videos VALUES(?,?,?)",
            [(f"prior{i}", "Known", f"Studio {i}") for i in range(0, 60, 2)],
        )
        for e in range(101):
            db.execute("DELETE FROM impressions")
            db.execute(
                "INSERT OR REPLACE INTO preferences VALUES(1,?)",
                (json.dumps({"exploration": e}),),
            )
            seen = set()
            for _ in range(3):
                assert ranking.refresh(db, rotate=True) == 15
                picks = ranking.available(db, True)
                assert sum(int(v["id"]) % 2 == 0 for v in picks) == targets(e)["new"]
                assert all(v["id"] not in seen for v in picks)
                seen.update(v["id"] for v in picks)
        assert db.execute("SELECT attempts FROM usage").fetchone()[0] == 8


@pytest.mark.parametrize("code,calls", [(503, 2), (429, 1), (403, 1)])
def test_feed_failure_isolation(tmp_path, monkeypatch, code, calls):
    path = tmp_path / "feeds"
    other = "UC" + "b" * 22
    with database(path) as db:
        db.execute("""INSERT INTO preferences VALUES(1,'{"replenish":true}')""")
        db.executemany("INSERT INTO channels VALUES(?,0)", [(CHANNEL,), (other,)])
    monkeypatch.setattr(supply, "active", lambda db: ranking.settings(db).replenish)
    monkeypatch.setattr(encoder, "cached", lambda *a: None)

    def fetch(client, channel):
        if channel == CHANNEL:
            httpx.Response(
                code, request=httpx.Request("GET", "https://example.invalid")
            ).raise_for_status()
        return xml(channel=other)

    monkeypatch.setattr(supply, "fetch", fetch)
    supply.update(path, Lock())
    with database(path) as db:
        assert db.execute("SELECT requests FROM supply").fetchone()[0] == calls
        assert db.execute("SELECT count(*) FROM candidates").fetchone()[0] == calls - 1
