from collections import Counter

import httpx
import numpy as np
import pytest

from sift import gateway
from sift.db import database
from sift.selection import choose


@pytest.mark.parametrize("percent", [49, 50, 51, 100])
def test_subject_creator_boundary(percent):
    items = [dict(id=str(j), creator=f"S{j}") for j in range(60)]
    home = {str(j): (1.0, "Repeated interest · Pottery") for j in range(20)}
    result = choose(
        items,
        np.eye(60),
        [],
        {f"s{j}" for j in range(20, 40)},
        {},
        percent,
        True,
        Counter(),
        home=home,
    )
    novel = [(int(i), r) for i, r in result if r.startswith("Explore")]
    assert len(result) == 15
    assert len(novel) == round(percent * 0.15)
    for i, reason in novel:
        assert (20 <= i < 40) == (percent <= 50)
        assert ("New creator" in reason) == (percent > 50)


def test_audio_missing_unknown_and_offline_are_excluded(tmp_path, monkeypatch):
    items = [
        dict(
            id=f"video{i:06d}",
            title=f"The pottery wheel number {i}",
            creator=f"Studio {i}",
        )
        for i in range(4)
    ]
    calls = []

    def post(self, url, **kwargs):
        calls.append(kwargs["json"])
        if len(calls) > 1:
            raise httpx.ConnectError("unavailable")
        return httpx.Response(
            200, request=httpx.Request("POST", url), json={"english": [items[0]["id"]]}
        )

    monkeypatch.setattr(gateway, "registration", lambda db, client: "test-only")
    monkeypatch.setattr(httpx.Client, "post", post)
    with database(tmp_path / "db") as db:
        gate = gateway.AudioGate(db)
        assert gate.eligible(items[:3]) == {items[0]["id"]}
        assert calls == [{"ids": [v["id"] for v in items[:3]]}]
        offline = gateway.AudioGate(db)
        assert offline.eligible(items) == {items[0]["id"]}
        assert offline.failed and len(calls) == 2
        assert not db.execute("SELECT 1 FROM actions").fetchone()
