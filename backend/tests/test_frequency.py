from collections import Counter

import numpy as np

from sift.db import database
from sift.frequency import pacing, rules
from sift.selection import choose


def test_series_inference_and_expiry(tmp_path):
    with database(tmp_path / "db") as db:
        pool = [
            dict(id=str(i), title=t, creator="Studio")
            for i, t in enumerate(
                ["Clay 123", "Clay123 bowl", "Clay123 vase", "Kiln", "Wheel"]
            )
        ]
        db.executemany(
            "INSERT INTO candidates VALUES(:id,:title,:creator,'feed',300,'en')", pool
        )
        pool.append(dict(id="other", title="Kiln", creator="Visitor"))
        pacing(db, pool, "Clay123", "Clay 123")
        assert pool[3]["pace"] == {"clay123": 1}
        assert not pool[-1]["pace"]
        db.execute("INSERT INTO impressions(batch,video) VALUES(1,'3')")
        pacing(db, pool, "", "Clay123")
        assert pool[4]["pace"] == {"clay123": 0}
        db.execute(
            "INSERT INTO candidates VALUES('other','Kiln','Visitor','feed',300,'en')"
        )
        db.execute("INSERT INTO impressions(batch,video) VALUES(4,'other')")
        pacing(db, pool, "", "Clay123")
        assert pool[4]["pace"] == {"clay123": 1}
        assert rules(" , ,,", "") == {}


def test_frequency_preserves_full_page_and_makes_space(tmp_path):
    pool = [
        dict(
            id=str(j),
            creator=f"Studio {j}",
            title=f"Lesson {j}"
            + (" (Official Audio)" if j < 9 else " Pottery" if j < 15 else ""),
        )
        for j in range(32)
    ]
    with database(tmp_path / "db") as db:
        pacing(db, pool, "Music", "Pottery")
    reasons = {
        v["id"]: (1.5 if i < 15 else 0.8, "Familiar series") for i, v in enumerate(pool)
    }

    def page(items):
        return choose(
            items,
            np.eye(len(items)),
            [],
            {v["creator"].lower() for v in items},
            {},
            0,
            True,
            Counter(),
            home=reasons,
        )

    picks = page(pool)
    assert len(picks) == 15
    assert sum(int(i) < 9 for i, _ in picks) <= 3
    assert sum(9 <= int(i) < 15 for i, _ in picks) <= 1
    assert len(page(pool[:15])) == 15
