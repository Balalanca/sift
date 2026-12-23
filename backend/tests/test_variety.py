"""Synthetic first-screen variety, language conflicts and slider distance."""

from collections import Counter
from hashlib import sha256

import numpy as np
import pytest

from sift import home, ranking, topics
from sift.db import database
from sift.selection import choose, subject_groups


def test_generic_verb_is_not_a_recurring_subject():
    assert home.keywords("played tried reacting watching pottery") == {"pottery"}


def test_cross_channel_spacing_without_excluding_matches():
    pool = [dict(id=str(j), creator=f"Studio {j}") for j in range(15)]
    evidence = {
        str(j): (
            1.1 if j < 10 else 0.9,
            "Repeated interest · " + ("Pottery" if j < 10 else f"Other {j}"),
        )
        for j in range(15)
    }

    def page():
        return choose(
            pool,
            np.eye(15),
            [],
            {v["creator"].lower() for v in pool},
            {},
            0,
            True,
            Counter(),
            home=evidence,
        )

    picks = page()
    assert len(picks) == 15
    assert sum("Pottery" in why for _, why in picks[:5]) == 1
    assert picks[0][0] == "0"
    for v in pool[:10]:
        v["recent_openings"] = 2
    assert int(page()[0][0]) >= 10
    for v in pool[:10]:
        v["recent_openings"] = 0
    pool[0]["recent_leads"] = 2
    assert page()[0][0] == "1"


def test_title_and_channel_spacing_do_not_invent_new_matches():
    pool = [dict(id=str(i), title="A final round") for i in range(5)]
    pool[-1]["title"] = "Chess tactics"
    evidence = {str(i): (1.0, "Repeated interest · Glazing") for i in range(2)}
    groups = subject_groups(pool, ["a", "a", "a", "b", "a"], evidence, list(range(5)))
    assert groups == {0: "glazing", 1: "glazing", 2: "glazing", 4: "chess"}
    assert len(evidence) == 2


def test_open_discovery_progresses_outward_and_max_ignores_affinity():
    pool = [dict(id=str(i), creator=str(i)) for i in range(2)]
    vectors = np.array([[0.2, 0.98], [0.34, -0.94]])
    topics = [dict(center=[1.0, 0.0], state="Established", label="Glazing")]

    def first(mix):
        return choose(pool, vectors, topics, set(), {}, mix, True, Counter(), home={})[
            0
        ][0]

    assert first(51) == "1"
    assert first(95) == "0"
    assert first(100) == "0"


def test_standalone_story_preferred_to_course_fragment():
    pool = [
        dict(id="a", creator="a", title="Hydrology lecture 6.mp4"),
        dict(id="b", creator="b", title="Why rivers change course"),
    ]

    def first(mix):
        return choose(pool, np.eye(2), [], set(), {}, mix, True, Counter(), home={})[0][
            0
        ]

    assert first(70) == "b"
    assert first(100) == "a"


@pytest.mark.parametrize(
    "title",
    [
        "Drawing landscapes in Hindi | Full tutorial",
        "Ocean journey (Spanish dub)",
        'Concert - "La vie en rose"',
    ],
)
def test_feed_label_does_not_override_audio_conflict(tmp_path, title, monkeypatch):
    with database(tmp_path / "db") as db:
        db.execute(
            "INSERT INTO title_language VALUES(?,1)",
            (sha256(("en-v3:" + title).encode()).digest(),),
        )
        db.execute(
            "INSERT INTO candidates VALUES('a',?,'Example','channel',300,'en')",
            (title,),
        )
        db.execute(
            "INSERT INTO candidates VALUES('b','French architecture in winter','Study','channel',300,'en')"
        )
        assert not topics.english(title, "en")
        assert [x["id"] for x in ranking.available(db)] == ["b"]
        monkeypatch.setattr(topics, "english", lambda *_: pytest.fail("reclassified"))
        assert [x["id"] for x in ranking.available(db)] == ["b"]


def test_specialized_channel_spacing_requires_two_days_and_respects_rejection(tmp_path):
    with database(tmp_path / "profile") as db:
        pool = [dict(id="new", creator="Board Club")]
        for n in (1, 2):
            db.execute(
                "INSERT INTO videos VALUES(?,?,'Board Club')",
                (str(n), f"Chess tournament {n}"),
            )
            db.execute(
                "INSERT INTO events VALUES(?,datetime('now',?))", (str(n), f"-{n} days")
            )
        home.channel_tiers(db, pool)
        assert pool[0]["channel_subject"] == "chess"
        db.execute(
            "INSERT INTO actions(video,title,creator,kind) VALUES('1','Chess tournament 1','Board Club','reject')"
        )
        new = [dict(id="new", creator="Board Club")]
        home.channel_tiers(db, new)
        assert "channel_subject" not in new[0]


@pytest.mark.parametrize(
    "creator,days,similarity,title,expected",
    [
        ("Board Club", (1, 3), 0.45, "Chess endgames", True),
        ("Board Club", (1, 1), 0.45, "Chess endgames", False),
        ("Board Club", (1, 3), 0.10, "Chess endgames", False),
        ("Board Club", (1, 3), 0.45, "Sculpting a bowl", False),
        ("Other Club", (1, 3), 0.45, "Chess endgames", False),
    ],
)
def test_home_topic_and_creator_joint_evidence(
    tmp_path, monkeypatch, creator, days, similarity, title, expected
):
    with database(tmp_path / "profile") as db:
        for index, age in enumerate(days):
            db.execute(
                "INSERT INTO videos VALUES(?,?,'Board Club')",
                (str(index), f"Chess openings {index}"),
            )
            db.execute(
                "INSERT INTO events VALUES(?,datetime('now',?))",
                (str(index), f"-{age} days"),
            )

        def encode(db, names):
            return np.array(
                [
                    [similarity, (1 - similarity**2) ** 0.5]
                    if name == title
                    else [1.0, 0.0]
                    for name in names
                ]
            ).reshape(-1, 2)

        monkeypatch.setattr(home, "cached", encode)
        monkeypatch.setattr(home, "english_titles", lambda db, titles: set(titles))
        pool = [dict(id="new", creator=creator, title=title, recent_channel=True)]
        result = home.evidence(db, pool, True, set())
        assert ("new" in result) == expected
        if expected:
            assert result["new"][1] == "Repeated interest · Chess"
            db.execute(
                "INSERT INTO actions(video,title,creator,kind) VALUES('0','Renamed after viewing','Board Club','reject')"
            )
            assert "new" not in home.evidence(db, pool, True, set())
