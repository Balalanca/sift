import io
import json
from collections import Counter
from threading import Lock

import numpy as np
import pytest

from sift import home, ranking, supply
from sift.db import database
from sift.selection import choose
from sift.takeout import channel_id, ingest

CHANNEL = "UC" + "h" * 22


def history(db, ages=(1, 3)):
    for i, age in enumerate(ages):
        db.execute(
            "INSERT INTO videos VALUES(?,?,'Chess school')",
            (f"seen{i}", f"Chess lesson {i}"),
        )
        db.execute(
            "INSERT INTO events VALUES(?,datetime('now',?))",
            (f"seen{i}", f"-{age} days"),
        )
        db.execute("INSERT INTO creator_links VALUES(?,?)", (f"seen{i}", CHANNEL))


@pytest.mark.parametrize(
    "ages,eligible",
    [((1,), False), ((1, 1), False), ((65, 66), False), ((1, 12), True)],
)
def test_creator_requires_distinct_recent_days(tmp_path, ages, eligible):
    with database(tmp_path / "db") as db:
        history(db, ages)
        assert bool(home.recurring(db)) == eligible
        db.execute(
            "INSERT INTO actions(video,title,creator,kind) VALUES('id','test','Chess school','less')"
        )
        assert not home.recurring(db)


def test_takeout_keeps_only_canonical_public_channel_ids(tmp_path):
    item = dict(
        title="Watched Chess lesson",
        titleUrl="https://youtu.be/abcdefghijk",
        time="2026-03-26T14:30:00Z",
        subtitles=[
            {"name": "School", "url": "https://www.youtube.com/channel/" + CHANNEL}
        ],
    )
    with database(tmp_path / "db") as db:
        ingest(db, io.BytesIO(json.dumps([item]).encode()))
        assert db.execute("SELECT channel FROM creator_links").fetchone()[0] == CHANNEL
    item["subtitles"][0]["url"] = "https://example.com/channel/" + CHANNEL
    assert not channel_id(item)


def test_even_a_perfect_cluster_match_needs_evidence(tmp_path, monkeypatch):
    with database(tmp_path / "db") as db:
        history(db)
        db.execute("""INSERT INTO preferences VALUES(1,'{"exploration":0}')""")
        db.executemany(
            "INSERT INTO candidates VALUES(?,?,?,'channel',500,'en')",
            [
                ("random", "The best official music video", "Unrelated"),
                ("actual", "A carefully played game", "Renamed channel"),
                ("anchored", "Chess tournament analysis", "New school"),
                ("known", "Chess tournament review", "Chess school"),
            ],
        )
        db.execute("INSERT INTO creator_links VALUES('actual',?)", (CHANNEL,))
        monkeypatch.setattr(
            ranking,
            "load",
            lambda db: {
                "version": "lite",
                "vectors": {
                    "random": [1.0, 0.0],
                    "actual": [0.0, 1.0],
                    "anchored": [0.5, 0.5],
                    "known": [0.5, 0.5],
                },
            },
        )
        monkeypatch.setattr(
            ranking,
            "adapted",
            lambda db, data: [
                dict(label="Other", state="Established", center=[1.0, 0.0])
            ],
        )
        assert ranking.refresh(db, rotate=True) == 1
        picks = {v["id"]: v["reason"] for v in ranking.available(db, True)}
        assert "actual" not in picks
        assert "anchored" not in picks
        assert picks["known"] == "Repeated interest · Chess • Familiar creator"
        assert "random" not in picks


@pytest.mark.parametrize(
    "enabled,intensity,requests",
    [(False, 0, []), (True, 100, []), (True, 0, [CHANNEL])],
)
def test_creator_requests_need_consent_and_familiar_slots(
    tmp_path, monkeypatch, enabled, intensity, requests
):
    path = tmp_path / "profile"
    with database(path) as db:
        history(db)
        db.execute(
            "INSERT INTO preferences VALUES(1,?)",
            (
                json.dumps(
                    dict(replenish=True, creator_feeds=enabled, exploration=intensity)
                ),
            ),
        )
        db.execute("INSERT INTO channels VALUES('reserved',9999999999)")
    calls = []
    monkeypatch.setattr(supply, "active", lambda db: True)
    monkeypatch.setattr(
        supply, "fetch", lambda client, channel: calls.append(channel) or b"<feed/>"
    )
    supply.update(path, Lock())
    assert calls == requests


@pytest.mark.parametrize("intensity,cap", [(0, 0), (2, 1), (5, 2), (10, 5), (20, 10)])
def test_low_exploration_caps_unfamiliar_channels(intensity, cap):
    pool = [dict(id=str(j), creator=f"School {j}") for j in range(32)]
    known = {f"school {i}" for i in range(18)}
    reasons = {
        v["id"]: (0.8 if i < 18 else 1.5, "Repeated interest · Chess")
        for i, v in enumerate(pool)
    }
    picks = choose(
        pool, np.eye(32), [], known, {}, intensity, True, Counter(), home=reasons
    )
    assert len(picks) == 15 - (intensity * 15 + 50) // 100
    assert sum("New creator" in reason for _, reason in picks) == cap
    assert all("Chess" in reason for _, reason in picks)


def test_often_watched_channel_can_stand_alone(tmp_path):
    with database(tmp_path / "db") as db:
        history(db, (2, 4, 7, 9))
        db.execute("INSERT INTO creator_links VALUES('actual',?)", (CHANNEL,))
        db.execute("INSERT INTO public_links VALUES('fake',?)", ("UC" + "k" * 22,))
        pool = [
            dict(id="actual", creator="New name", title="Baking bread"),
            dict(id="fake", creator="Chess school", title="Baking bread"),
        ]
        assert home.channel_tiers(db, pool) == {"actual": 2}
        assert set(home.evidence(db, pool, False, {"actual"})) == {"actual"}


@pytest.mark.parametrize(
    "consent,intensity,checks",
    [(False, 0, 0), (True, 0, 0), (True, 30, 1), (True, 100, 0)],
)
def test_matching_feed_lookups_are_independent(
    tmp_path, monkeypatch, consent, intensity, checks
):
    path = tmp_path / "feeds"
    with database(path) as db:
        db.execute(
            "INSERT INTO preferences VALUES(1,?)",
            (
                json.dumps(
                    dict(replenish=True, related_feeds=consent, exploration=intensity)
                ),
            ),
        )
        db.execute("INSERT INTO channels VALUES('reserved',9999999999)")
    calls = []
    monkeypatch.setattr(supply, "active", lambda db: True)
    monkeypatch.setattr(supply, "related", lambda db, now, n: [CHANNEL] if n else [])
    monkeypatch.setattr(
        supply, "fetch", lambda client, channel: calls.append(channel) or b"<feed/>"
    )
    supply.update(path, Lock())
    assert calls == [CHANNEL] * checks


def test_single_rejection_is_not_a_channel_block(tmp_path):
    with database(tmp_path / "db") as db:
        history(db)
        db.execute(
            """INSERT INTO actions(video,title,creator,kind) VALUES('id','Travel diaries','Chess school','reject')"""
        )
        pool = [
            dict(id="new", creator="Chess school", title="Chess tournament"),
            dict(id="copy", creator="Chess school", title="Travel diaries!"),
        ]
        assert CHANNEL in home.recurring(db)
        assert set(home.evidence(db, pool, False, {"new", "copy"})) == {"new"}
        db.execute(
            """INSERT INTO actions(video,title,creator,kind) VALUES('id','Travel diaries','Chess school','block')"""
        )
        assert not home.evidence(db, pool, False, {"new", "copy"})


def test_reuploaded_title_does_not_create_recurring_interest(tmp_path):
    with database(tmp_path / "db") as db:
        history(db)
        db.execute("UPDATE videos SET title='Chess lesson'")
        assert not home.evidence(
            db,
            [dict(id="new", creator="Another school", title="Chess tournament")],
            False,
        )


def test_same_title_once_per_batch():
    pool = [
        dict(id="a", creator="A", title="Chess Opening"),
        dict(id="b", creator="B", title=" chess  opening "),
    ]
    assert len(choose(pool, np.eye(2), [], set(), {}, 100, True, Counter())) == 1


def test_local_language_cache_reused_after_restart(tmp_path, monkeypatch):
    from sift import topics

    path = tmp_path / "db"
    calls = []
    monkeypatch.setattr(
        topics, "english", lambda title: calls.append(title) or title == "Chess"
    )
    for _ in range(2):
        with database(path) as db:
            assert topics.english_titles(db, ["Chess", "Chess", "Unknown"]) == {"Chess"}
    assert sorted(calls) == ["Chess", "Unknown"]


def test_channel_series_and_dislike_affect_order_without_blocking(
    tmp_path, monkeypatch
):
    with database(tmp_path / "db") as db:
        history(db, (2, 4, 7, 9))
        db.execute(
            "INSERT INTO actions(video,title,creator,kind) VALUES('id','Travel diaries','Chess school','reject')"
        )
        pool = [
            dict(id=str(i), creator="Chess school", title=t)
            for i, t in enumerate(
                ["Tactics for beginners", "City walks", "Family vacation"]
            )
        ]

        def embedding(db, texts):
            vectors = {
                "Tactics for beginners": [0.8, 0.6, 0.0],
                "City walks": [0.0, 1.0, 0.0],
                "Family vacation": [0.0, 0.8, 0.6],
                "Travel diaries": [0.0, 0.0, 1.0],
            }
            return np.array(
                [vectors.get(t, [1.0, 0.0, 0.0]) for t in texts], dtype=float
            ).reshape(-1, 3)

        monkeypatch.setattr(home, "cached", embedding)
        first = home.evidence(db, pool, True, {"0", "1", "2"})
        assert first["0"][0] == first["1"][0]
        for item in pool:
            item["offered_creator"] = True
        scores = home.evidence(db, pool, True, {"0", "1", "2"})
        assert scores["0"][0] > scores["1"][0] > scores["2"][0]


def test_guided_picks_use_channel_strength_and_rotate_recent_creators():
    pool = [
        dict(id=str(i), creator=str(i), affinity=x, creator_gap=gap)
        for i, (x, gap) in enumerate([(0.9, 0), (0.85, 4), (0.2, 4)])
    ]
    result = choose(
        pool, np.eye(3), [], {"0", "1", "2"}, {}, 5, True, Counter(), home={}
    )
    assert result == [("1", "Explore a new subject • Familiar creator")]
    pool[1]["recent_similarity"] = 0.95
    result = choose(
        pool, np.eye(3), [], {"0", "1", "2"}, {}, 5, True, Counter(), home={}
    )
    assert result[0][0] == "2"


def test_guided_fallback_only_counts_once():
    pool = [
        dict(
            id=str(i),
            creator=str(i),
            channel_fallback=(1.0, "From a channel you watch often"),
        )
        for i in range(2)
    ]
    pool[1]["adjacent_angle"] = True
    result = choose(
        pool, np.eye(2), [], {"0", "1"}, {}, 5, True, Counter(), home={}, excluded={"0"}
    )
    assert dict(result) == {
        "0": "From a channel you watch often • Familiar creator",
        "1": "Explore a new angle • Familiar creator",
    }


def test_guided_mix_does_not_discard_familiar_topic_on_known_channel():
    pool = [dict(id=str(i), creator=str(i)) for i in range(15)]
    result = choose(
        pool,
        np.eye(15),
        [],
        {v["creator"] for v in pool},
        {},
        50,
        True,
        Counter(),
        home={str(i): (1.0, "Repeated interest · Chess") for i in range(7)},
    )
    assert len(result) == 15
    assert sum(reason.startswith("Explore") for _, reason in result) == 8


def test_home_conserves_singletons_only_with_limited_supply():
    for unique in [15, 30]:
        pool = [dict(id=str(j), creator=str(j)) for j in range(unique)]
        pool.extend([dict(id="extra" + str(j), creator="Series") for j in range(5)])
        known = {v["creator"].lower() for v in pool}
        scores = {
            v["id"]: (
                0.9 if v["creator"] == "Series" else 1.0,
                "Repeated interest · Chess",
            )
            for v in pool
        }
        first = choose(
            pool, np.eye(len(pool)), [], known, {}, 0, True, Counter(), home=scores
        )
        assert all(not k.startswith("extra") for k, _ in first)
        picks = choose(
            pool,
            np.eye(len(pool)),
            [],
            known,
            {},
            0,
            True,
            Counter({"prior": 1}),
            home=scores,
        )
        assert len(picks) == 15
        assert sum(k.startswith("extra") for k, _ in picks) == int(unique == 15)


def test_generic_formats_do_not_explain_subjects():
    assert not home.keywords("ranked level setup update")
    tags = home.subject_tags("Copper & Brass - Moonlight", (), True)
    assert tags[0] == "copper & brass"
    assert "copper & brass" in home.phrases("Copper & Brass – Daylight")


def test_stream_notice_yields_to_specific_titles():
    pool = [
        dict(id="a", creator="a", title="20K TONIGHT WITH FRIENDS"),
        dict(id="b", creator="b", title="Practical tactics for beginners"),
    ]
    assert home.announcement(pool[0]["title"])
    assert not home.announcement("Tonight we study ceramic glazing techniques")
    picks = choose(
        pool,
        np.eye(2),
        [],
        {"a", "b"},
        {},
        0,
        True,
        Counter(),
        home={"a": (1.0, "channel"), "b": (0.9, "channel")},
    )
    assert picks[0][0] == "b"


def test_guided_weak_topic_does_not_outrank_strong_familiar():
    pool = [dict(id="a", creator="a"), dict(id="b", creator="b")]
    picks = choose(
        pool,
        np.eye(2),
        [],
        {"b"},
        {},
        25,
        True,
        Counter(),
        home={"a": (0.85, "topic"), "b": (0.95, "topic")},
    )
    assert picks[0][0] == "b"


def test_discovery_prefers_standalone_videos_and_skips_classifieds():
    pool = [
        dict(id=str(i), creator=str(i), title=t)
        for i, t in enumerate(
            [
                "House for sale in Lakeside",
                "Garden tour Ep. 12",
                "Making a garden gate",
                "Garden tour Part 1",
            ]
        )
    ]
    picks = choose(pool, np.eye(4), [], set(), {}, 100, True, Counter())
    assert [key for key, _ in picks] == ["2", "3", "1"]


def test_track_editions_share_a_key_but_distinct_songs_do_not():
    track = home.work_key("Paper Boats – Moonlight (Club Remix)")
    assert track and track == home.work_key(
        "Paper Boats - The Making of 'Moonlight' | Studio"
    )
    assert track != home.work_key("Paper Boats - Daylight (Official Audio)")
    assert track != home.work_key("Other Band - Moonlight")
    assert home.work_key("Moonlight") is None


def test_fresh_song_beats_alternate_version():
    pool = [
        dict(id="mix", creator="a", recent_work=True),
        dict(id="fresh", creator="a"),
    ]
    picks = choose(
        pool,
        np.eye(2),
        [],
        {"a"},
        {},
        0,
        True,
        Counter(),
        home={"mix": (1.1, "topic"), "fresh": (0.9, "topic")},
    )
    assert picks[0][0] == "fresh"


@pytest.mark.parametrize("intensity", [0, 10, 25, 50, 51, 75, 100])
def test_three_pages_keep_mix_and_unique_picks(intensity):
    # Enough independent channels to fill even an all-discovery sequence.
    pool = [
        dict(id=str(j), creator=f"Studio {j}", title=f"Story {j}") for j in range(90)
    ]
    known = {v["creator"].lower() for v in pool} if intensity <= 50 else set()
    home_scores = {v["id"]: (1.0, "Repeated interest · Chess") for v in pool[:45]}
    exposures = Counter()
    seen = set()
    for _ in range(3):
        page = choose(
            pool,
            np.eye(len(pool)),
            [dict(center=np.zeros(len(pool)), state="Established", label="Chess")],
            known,
            {},
            intensity,
            True,
            exposures,
            home=home_scores,
        )
        assert len(page) == 15
        assert (
            sum(reason.startswith("Explore") for _, reason in page)
            == (15 * intensity + 50) // 100
        )
        assert not seen.intersection(key for key, _ in page)
        seen.update(key for key, _ in page)
        exposures.update(f"studio {key}" for key, _ in page)
        pool = [v for v in pool if v["id"] not in seen]


def test_series_match_uses_recent_distinct_titles_from_same_creator(tmp_path):
    with database(tmp_path / "series") as db:
        rows = [
            ("Clay wheel trimming", "Potter", 1),
            ("Clay wheel tools", "Potter", 3),
            ("Clay wheel tools", "Potter", 2),
            ("Glazing secrets", "Potter", 95),
            ("Glazing secrets", "Other", 1),
            ("Glazing secrets", "Potter", 2),
        ]
        for i, (title, creator, age) in enumerate(rows):
            db.execute("INSERT INTO videos VALUES(?,?,?)", (str(i), title, creator))
            db.execute(
                "INSERT INTO events VALUES(?,datetime('now',?))",
                (str(i), f"-{age} days"),
            )
        db.execute(
            "INSERT INTO actions(video,title,creator,kind) VALUES('5','Glazing secrets','Potter','reject')"
        )
        pool = [
            dict(title=t, creator="potter")
            for t in ("Clay wheel trimming", "Glazing secrets")
        ]
        home.series_matches(db, pool)
        assert 0.5 < pool[0]["series_match"] < 1
        assert pool[1]["series_match"] == 0


def test_numbered_subjects_are_not_generic_episode_numbers():
    assert home.keywords("simulator101 episode23 level500") == {"simulator101"}


def test_masked_title_cannot_win_with_a_single_topic_word():
    pool = [
        dict(id="a", creator="a", title="Chess ████"),
        dict(id="b", creator="b", title="Chess endgame training"),
    ]
    picks = choose(
        pool,
        np.eye(2),
        [],
        {"a", "b"},
        {},
        0,
        True,
        Counter(),
        home={"a": (1.2, "Chess"), "b": (0.9, "Chess")},
    )
    assert picks[0][0] == "b"


def test_masked_title_keeps_page_membership_and_discovery_spacing():
    pool = [dict(id=str(j), creator=str(j), title=f"Video {j}") for j in range(18)]
    scores = {str(j): (1.0, "topic") for j in range(9)}

    def page():
        return choose(
            pool, np.eye(18), [], set(scores), {}, 51, True, Counter(), home=scores
        )

    before = page()
    first = before[0][0]
    pool[int(first)]["title"] = "Hidden █████"
    after = page()
    assert set(before) == set(after)
    assert [key in scores for key, _ in before] == [key in scores for key, _ in after]
    assert before[0] != after[0]


def test_rejection_removes_familiarity_until_undo(tmp_path):
    with database(tmp_path / "db") as db:
        history(db, (1, 3, 5, 7))
        pool = [dict(id="new", creator="Chess school")]
        assert home.channel_tiers(db, pool) == {"new": 2}
        db.execute(
            "INSERT INTO actions(video,title,creator,kind) SELECT id,title,creator,'reject' FROM videos WHERE id!='seen0'"
        )
        assert home.channel_tiers(db, pool) == {"new": 1}
        assert not home.recurring(db)
        db.execute("UPDATE actions SET active=0")
        assert home.channel_tiers(db, pool) == {"new": 2}
        assert CHANNEL in home.recurring(db)


@pytest.mark.parametrize("intensity", [0, 100])
def test_promotion_moves_down_without_changing_quota(intensity):
    pool = [
        dict(id=str(i), creator=str(i), title=f"Chess study {i}") for i in range(15)
    ]
    pool[0]["title"] = "Subscribe to win a free chess set"
    home = {str(i): (1.0, "Chess") for i in range(15)} if not intensity else {}
    page = choose(
        pool, np.eye(15), [], set(home), {}, intensity, True, Counter(), home=home
    )
    assert len(page) == 15
    assert page[-1][0] == "0"


def test_slider_progression_with_equally_strong_evidence():
    pool = [dict(id=str(j), creator=f"Studio {j}") for j in range(60)]
    known = {f"studio {i}" for i in range(40)}
    evidence = {
        str(i): (1.1, "Repeated interest · Chess") for i in [*range(20), *range(40, 60)]
    }
    for mix, expected in [(0, 0), (10, 3), (25, 6), (50, 7)]:
        picks = choose(
            pool, np.eye(60), [], known, {}, mix, True, Counter(), home=evidence
        )
        assert len(picks) == 15
        assert sum("New creator" in reason for _, reason in picks) == expected
        assert all(
            not reason.startswith("Explore") or "Familiar creator" in reason
            for _, reason in picks
        )


@pytest.mark.parametrize(
    "ages,channel,eligible",
    [
        ((2, 4), True, True),
        ((2, 2), True, False),
        ((2, 4), False, False),
        ((51, 55), True, False),
    ],
)
def test_series_needs_two_recent_days_and_channel_identity(
    tmp_path, monkeypatch, ages, channel, eligible
):
    with database(tmp_path / "db") as db:
        history(db, ages)
        vectors = {
            "Chess lesson 0": [1.0, 0.0, 0.0],
            "Chess lesson 1": [0.0, 1.0, 0.0],
            "A quiet evening": [0.7, 0.6, 0.38],
        }
        monkeypatch.setattr(
            home, "cached", lambda db, titles: np.array([vectors[t] for t in titles])
        )
        monkeypatch.setattr(home, "english_titles", lambda db, titles: set(titles))
        pool = [
            dict(
                id="new",
                creator="Chess school",
                title="A quiet evening",
                recent_channel=channel,
            )
        ]
        scores = home.evidence(db, pool, True, set())
        assert ("new" in scores) == eligible
        if eligible:
            assert scores["new"][1] == "Repeated interest · Familiar series"


def test_cache_is_local_reuses_only_unchanged_evidence_and_respects_undo(
    tmp_path, monkeypatch
):
    memo = home.EvidenceCache()
    calls = []

    def vectors(db, titles):
        calls.extend(titles)
        return np.array([[1.0, 0.0] for _ in titles]).reshape(-1, 2)

    monkeypatch.setattr(home, "cached", vectors)
    monkeypatch.setattr(home, "english_titles", lambda db, titles: set(titles))
    with database(tmp_path / "db") as db:
        history(db)
        item = dict(
            id="new",
            creator="Chess school",
            title="Chess tournament analysis",
            recent_channel=True,
        )

        def run(trusted=None):
            return home.evidence(db, [item], True, trusted, memo)

        original = run()
        assert "new" in original and calls
        calls.clear()
        assert run() == original and not calls
        db.execute(
            "INSERT INTO actions(video,title,creator,kind) VALUES('new','Chess tournament analysis','Chess school','reject')"
        )
        assert not run()
        db.execute("UPDATE actions SET active=0")
        assert run() == original
        item["title"] = "A garden at dawn"
        assert not run()
        assert "new" in run({"new"})
        item["offered_creator"] = True
        assert run({"new"}) == home.evidence(db, [item], True, {"new"})
        assert not run()
        db.execute(
            "INSERT INTO actions(video,title,creator,kind) VALUES('other','A lovely day','Studio','worth')"
        )
        assert run()["new"][1].startswith("Close to a video")
        db.execute("DELETE FROM actions")
        item["title"] = "Chess tournament analysis"
        assert run()
        db.execute("DELETE FROM events")
        assert not run()
        memo.clear()
        assert not memo.entries and not memo.profile


@pytest.mark.parametrize("second, eligible", [(0.36, True), (0.28, False)])
def test_recurring_specific_series_requires_two_strong_matches(
    tmp_path, monkeypatch, second, eligible
):
    with database(tmp_path / "db") as db:
        history(db)
        db.execute(
            "UPDATE videos SET title=CASE id WHEN 'seen0' THEN 'Glazeworks copper' ELSE 'Glazeworks cobalt' END"
        )
        vectors = {
            "Glazeworks copper": [1, 0, 0],
            "Glazeworks cobalt": [0, 1, 0],
            "Glazeworks crimson": [0.48, second, 0.8],
        }
        monkeypatch.setattr(
            home, "cached", lambda db, titles: np.array([vectors[t] for t in titles])
        )
        monkeypatch.setattr(home, "english_titles", lambda db, titles: set(titles))
        item = dict(
            id="new",
            creator="Chess school",
            title="Glazeworks crimson",
            recent_channel=True,
        )
        assert ("new" in home.evidence(db, [item], True, set())) == eligible
