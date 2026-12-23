import csv
import random
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from .curation import controls
from .encoder import EncoderUnavailable, cached
from .frequency import pacing
from .gateway import AudioGate
from .home import (
    EvidenceCache,
    channel_tiers,
    evidence,
    phrases,
    recurring,
    series_matches,
    work_key,
)
from .model import NEURAL, adapted, load, public_profile
from .selection import choose, targets
from .takeout import ID
from .topics import ROOTS, ambiguous_audio, english_titles, normalized, recheck_case


class Video(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    id: str = Field(pattern=f"^{ID}$")
    title: str = Field(min_length=1, max_length=512)
    creator: str = Field(min_length=1, max_length=160)
    seconds: int | None = Field(default=None, gt=0)
    language: str = Field(default="", max_length=12)


class Action(Video):
    expected: str | None = None
    kind: Literal[
        "worth",
        "reject",
        "more",
        "less",
        "save",
        "remove",
        "block",
        "watched",
        "undo",
        "unblock",
    ]
    source: Literal["popup", "youtube"] = "popup"


class Settings(BaseModel):
    exploration: int = Field(default=30, ge=0, le=100)
    shorts: bool = False
    thumbnails: bool = True
    replenish: bool = False
    creator_feeds: bool = False
    older_uploads: bool = False
    related_feeds: bool = False
    audio_check: bool = False
    languages: Literal["en"] = "en"
    aliases: dict[str, str] = Field(default_factory=dict, max_length=150)
    weights: dict[str, Literal[-2, -1, 1]] = Field(default_factory=dict, max_length=150)
    moves: dict[str, str] = Field(default_factory=dict, max_length=150)
    suppress: str = Field(default="", max_length=500)
    less_often: str = Field(default="", max_length=250)
    rarely: str = Field(default="", max_length=250)


def settings(db: sqlite3.Connection) -> Settings:
    row = db.execute("SELECT payload FROM preferences").fetchone()
    if not row:
        return Settings()
    import json

    return Settings.model_validate({**json.loads(row[0]), "languages": "en"})


def seed(db: sqlite3.Connection) -> None:
    with Path(__file__).with_name("starter.csv").open(encoding="utf8") as f:
        db.executemany(
            "INSERT OR IGNORE INTO candidates VALUES(?,?,?,'starter',NULL,'en')",
            [(v, t, c) for v, c, t in csv.reader(f)],
        )


def record(db: sqlite3.Connection, a: Action) -> bool:
    db.execute("BEGIN IMMEDIATE")
    if a.kind == "unblock":
        changed = db.execute(
            "UPDATE actions SET active=0 WHERE creator=? AND kind='block'", (a.creator,)
        )
        return bool(changed.rowcount)
    if a.kind == "undo":
        action = db.execute(
            "SELECT id,kind FROM actions WHERE active=1 AND video=? ORDER BY id DESC LIMIT 1",
            (a.id,),
        ).fetchone()
        if action and (not a.expected or a.expected == action["kind"]):
            last = action["id"]
            db.execute("UPDATE actions SET active=0 WHERE id=?", (last,))
            db.execute("UPDATE actions SET active=1 WHERE active=?", (-last,))
            return True
        return False
    opposite = {
        "more": "less",
        "less": "more",
        "worth": "reject",
        "reject": "worth",
        "watched": "save",
        "remove": "save",
        "save": "remove",
    }
    inserted = db.execute(
        "INSERT OR IGNORE INTO actions(video,title,creator,kind,source) VALUES(?,?,?,?,?)",
        (a.id, a.title, a.creator, a.kind, a.source),
    )
    # A negative action ID points to the event that superseded this one.
    if inserted.rowcount and inserted.lastrowid and a.kind in opposite:
        db.execute(
            "UPDATE actions SET active=? WHERE video=? AND kind=? AND active=1",
            (-inserted.lastrowid, a.id, opposite[a.kind]),
        )

    return bool(inserted.rowcount)


def available(
    db: sqlite3.Connection,
    current: bool = False,
    *,
    rotate: bool = False,
    offset: int = 0,
) -> list[dict]:
    query = """SELECT c.* """
    if current:
        # Keep only the most recent batch, even when it contains fewer than 15 picks.
        query += """,i.reason,EXISTS(SELECT 1 FROM impressions old WHERE old.video=c.id AND old.batch<i.batch) AS returning_pick,i.batch=(SELECT max(batch) FROM impressions) AS latest,(SELECT story FROM origin WHERE video=c.id) story
        FROM candidates c JOIN (
            SELECT video,reason,batch,rowid AS position FROM impressions
            WHERE batch=(SELECT max(batch) FROM impressions) - ?
            ORDER BY batch DESC,rowid LIMIT 15
        ) i ON c.id=i.video WHERE 1"""
    elif rotate:
        # Never put the current selection straight back. Refill familiar slots
        # only from untouched earlier suggestions, oldest batch first.
        query += """,prev.last_batch FROM candidates c LEFT JOIN (
            SELECT video,max(batch) last_batch FROM impressions GROUP BY video
        ) prev ON prev.video=c.id WHERE c.source!='starter'
        AND (prev.last_batch IS NULL OR prev.last_batch < (SELECT max(batch) FROM impressions))
        AND c.id NOT IN (SELECT video FROM actions WHERE active=1 AND kind NOT IN ('remove','unblock'))"""
    else:
        query += "FROM candidates c WHERE id NOT IN (SELECT video FROM impressions WHERE created>datetime('now','-30 days'))"
    query += """ AND c.id NOT IN (SELECT id FROM videos)
 AND c.id NOT IN (SELECT video FROM actions WHERE active=1 AND kind IN ('reject','watched'))
 AND c.id NOT IN (SELECT video FROM checks WHERE status='unavailable' AND checked>datetime('now','-7 days'))
 """
    blocked = {
        row[0].strip().casefold()
        for row in db.execute(
            "SELECT creator FROM actions WHERE active=1 AND kind='block'"
        )
    }
    s = settings(db)
    if current:
        if s.exploration == 0:
            query += " AND (c.source='starter' OR (i.reason LIKE '%Familiar creator' AND (i.reason LIKE 'Repeated interest%' OR i.reason LIKE 'Close to a video%' OR i.reason LIKE 'From a channel you watch often%')))"
        elif s.exploration <= 50:
            query += " AND NOT (i.reason LIKE 'Explore a new subject%' AND i.reason NOT LIKE '%Familiar creator')"
        if s.exploration == 100 and s.audio_check:
            query += " AND EXISTS(SELECT 1 FROM public_cache WHERE key='audio:'||c.id AND payload='en' AND expires>unixepoch())"
        query += " ORDER BY i.batch DESC,i.position"
    else:
        query += " AND c.id NOT IN (SELECT video FROM origin WHERE created<datetime('now','-28 days'))"
    suppressed = [t.strip().casefold() for t in s.suppress.split(",") if t.strip()]
    rows = [
        dict(c)
        for c in db.execute(query, (offset,) if current else ())
        if c["creator"].strip().casefold() not in blocked
        and (s.shorts or not c["seconds"] or c["seconds"] > 180)
        and (
            not c["language"]
            or c["language"].lower().replace("_", "-").split("-")[0] == "en"
        )
        and not any(t in c["title"].casefold() for t in suppressed)
    ]
    # Only unlabelled or ambiguous titles need classification.
    # Cache those decisions under the same versioned key as imported history.
    uncertain = {
        r["title"]
        for r in rows
        if not r["language"] or recheck_case(r["title"]) or ambiguous_audio(r["title"])
    }
    if uncertain:
        # A standalone catalogue read must not leave a transaction open:
        # discover reserves its own write lock after checking local stock.
        if db.in_transaction:
            accepted = english_titles(db, list(uncertain))
        else:
            with db:
                accepted = english_titles(db, list(uncertain))
        rows = [
            r for r in rows if r["title"] not in uncertain or r["title"] in accepted
        ]
    if s.weights:
        rows = controls(rows, s.weights, public_profile(db).get("atlas", []), s.moves)
    if current:
        if any(c["source"] != "starter" for c in rows):
            rows = [c for c in rows if c["source"] != "starter"]
        unique: dict[str, dict] = {}
        for c in rows:
            unique.setdefault(c["creator"].strip().casefold(), c)
        return list(unique.values())
    return rows


def feedback_scores(candidates: Any, examples: Any, weights: Any) -> Any:
    similarities = candidates @ examples.T
    similarities.data[similarities.data < 0.18] = 0
    return similarities @ weights


def refresh(
    db: sqlite3.Connection,
    *,
    rotate: bool = False,
    offline: bool = False,
    memo: EvidenceCache | None = None,
) -> int:
    import numpy  # noqa: F401
    from threadpoolctl import threadpool_limits

    with threadpool_limits(limits=1):
        prefs = settings(db)
        gate = AudioGate(db) if prefs.exploration == 100 and prefs.audio_check else None
        if gate is not None and offline:
            gate.failed = True  # cached labels only
        try:
            return _refresh(
                db, rotate=rotate, window=1200 if rotate else 0, gate=gate, memo=memo
            )
        except EncoderUnavailable:
            # Cache-only reads do not need an inference session. If the first
            # miss finds a broken provider, use the regular local fallback.
            if offline:
                raise
            from .model import rebuild

            rebuild(db)
            return _refresh(
                db, rotate=rotate, window=1200 if rotate else 0, gate=gate, memo=memo
            )


def _refresh(
    db: sqlite3.Connection,
    *,
    rotate: bool,
    window: int,
    gate: AudioGate | None,
    memo: EvidenceCache | None = None,
) -> int:
    import numpy as np

    data = load(db)
    topics = adapted(db, data)
    vec = data["vectors"]
    familiar = {
        (r[0] or "").strip().casefold()
        for r in db.execute(
            "SELECT creator FROM videos UNION SELECT creator FROM actions WHERE active=1"
        )
    }
    exp = settings(db).exploration
    signals = {"reject": -0.4, "worth": 0.12, "more": 0.35, "less": -0.35, "save": 0.05}
    pool = available(db, rotate=rotate)

    if (topics or db.execute("SELECT 1 FROM preferences").fetchone()) and (
        any(c["source"] != "starter" for c in pool)
        or db.execute(
            "SELECT 1 FROM impressions JOIN candidates ON video=id WHERE source!='starter' LIMIT 1"
        ).fetchone()
    ):
        pool = [c for c in pool if c["source"] != "starter"]
    if not pool:
        return 0
    if all(c["source"] == "starter" for c in pool):
        if db.execute("SELECT 1 FROM preferences").fetchone():
            return 0
        batch = db.execute(
            "SELECT coalesce(max(batch),0)+1 FROM impressions"
        ).fetchone()[0]
        db.executemany(
            "INSERT INTO impressions(batch,video,reason) VALUES(?,?,'Starter example')",
            [(batch, c["id"]) for c in pool[:15]],
        )
        return min(15, len(pool))
    sampled = False
    if rotate:
        seen_titles = {
            " ".join(row[0].casefold().split())
            for row in db.execute(
                "SELECT DISTINCT title FROM candidates JOIN impressions ON video=id UNION SELECT title FROM videos WHERE title IS NOT NULL"
            )
        }
        pool = [
            v
            for v in pool
            if v.get("last_batch")
            or " ".join(v["title"].casefold().split()) not in seen_titles
        ]
        if not pool:
            return 0
    exposures = Counter(
        r[0].strip().casefold()
        for r in db.execute(
            "SELECT creator FROM impressions JOIN candidates ON video=candidates.id WHERE created>datetime('now','-90 days')"
        )
    )
    home = None
    if db.execute(
        "SELECT 1 FROM events UNION SELECT 1 FROM actions WHERE active=1 LIMIT 1"
    ).fetchone():
        linked = {r[0] for r in db.execute("SELECT video FROM creator_links")}
        familiar.update(
            v["creator"].strip().casefold() for v in pool if v["id"] in linked
        )
        if exp == 100:
            pool = [v for v in pool if v["id"] not in linked]
        else:
            trusted_ids = None
            if exp <= 50:
                affinity: dict[str, float] = {}
                tiers = channel_tiers(db, pool, affinity)
                if exp == 0:
                    pool = [v for v in pool if v["id"] in tiers]
                for v in pool:
                    v["offered_creator"] = v["creator"].strip().casefold() in exposures
                    v["recent_channel"] = v["id"] in tiers
                    v["affinity"] = affinity.get(v["id"], 0.0)
                if exp < 25:
                    trusted_ids = {k for k, tier in tiers.items() if tier == 2}
            home = evidence(db, pool, data["version"] == NEURAL, trusted_ids, memo)
            if 0 < exp <= 50:
                trusted = recurring(db)
                known_ids = {
                    vid
                    for vid, channel in db.execute(
                        "SELECT video,channel FROM creator_links"
                    )
                    if channel in trusted
                }
                pool = [v for v in pool if v["id"] in home or v["id"] in known_ids]
                # Let an unfamiliar topic on a regular channel compete for a
                # guided slot even if the channel alone qualifies for Home.
                if trusted_ids and targets(exp)["new"]:
                    for v in pool:
                        key = v["id"]
                        if (
                            key in known_ids
                            and key in home
                            and home[key][1].startswith("From a channel")
                        ):
                            v["channel_fallback"] = home.pop(key)
            else:
                pool = [
                    v
                    for v in pool
                    if v["id"] in home or (exp and v["id"] not in linked)
                ]
        if not pool:
            return 0
    if gate is not None:
        # Discovery never recycles an ID. An offline run cannot make an
        # unknown label usable, so do not score thousands of impossible rows.
        pool = [
            v
            for v in pool
            if not v.get("last_batch")
            and (
                gate.labels.get(v["id"]) == "en"
                or (not gate.failed and v["id"] not in gate.labels)
            )
        ]
        if not pool:
            return 0
    if window and len(pool) > window:
        unseen = [v for v in pool if not v.get("last_batch")]
        if len(unseen) >= window:
            sampled = True
            # Keep verified English candidates in scope before spending another
            # metadata batch. All novelty and exclusion rules still apply.
            anchored, rest = [], []  # type: tuple[list[dict], list[dict]]
            # Returning grounded picks can be needed to fill a narrow bucket.
            # Include them now instead of rerunning novelty on the entire index.
            if home:
                anchored.extend(
                    v for v in pool if v.get("last_batch") and v["id"] in home
                )
            for v in unseen:
                known = (home and v["id"] in home) or (
                    gate is not None and gate.labels.get(v["id"]) == "en"
                )
                (anchored if known else rest).append(v)
            pool = anchored + random.SystemRandom().sample(rest, min(len(rest), window))
    if rotate and exposures and exp <= 50 and home and data["version"] == NEURAL:
        series_matches(db, [v for v in pool if v["id"] in home])
    examples_raw = [
        (signals[k], title)
        for title, k in db.execute(
            "SELECT title,kind FROM actions WHERE active=1 ORDER BY id DESC LIMIT 1000"
        )
        if k in signals
    ]
    accepted = english_titles(db, [t for _, t in examples_raw])
    feedback = [(w, t) for w, t in examples_raw if t in accepted]
    bias: dict[str, float] = {}
    if feedback:
        # A small secondary index also covers explicit feedback outside the catalogue.
        from .lexical import matrix as features

        texts = [c["title"] for c in pool] + [t for _, t in feedback]
        if any(t.strip() for t in texts):
            matrix = features(texts, "feedback")
            # Common fragments such as "the" must not accumulate into a vote
            # against the entire catalogue as the feedback history grows.
            weights = np.array([w for w, _ in feedback])
            examples = matrix[len(pool) :]
            for start in range(0, len(pool), 128):
                batch = pool[start : start + 128]
                scores = feedback_scores(
                    matrix[start : start + len(batch)], examples, weights
                )
                bias.update(
                    {
                        c["id"]: float(value)
                        for c, value in zip(batch, scores, strict=True)
                    }
                )
    random.SystemRandom().shuffle(pool)
    neural = data["version"] == NEURAL
    if neural:
        vectors = cached(db, [v["title"] for v in pool])
    else:
        size = len(topics[0]["center"]) if topics else 1
        vectors = np.array(
            [vec.get(v["id"], [0.0] * size) for v in pool], dtype=np.float32
        )
    if rotate:
        recent_rows = list(
            db.execute("""SELECT title,creator,coalesce(reason,'') AS reason,(SELECT max(batch) FROM impressions)-batch age,
                row_number() OVER (PARTITION BY batch ORDER BY impressions.rowid) position
            FROM candidates JOIN impressions ON video=id
            WHERE batch>(SELECT max(batch)-4 FROM impressions) ORDER BY batch""")
        )
        if recent_rows:
            # The most recent appearance wins, including for guided discoveries.
            works = {key for r in recent_rows if (key := work_key(r["title"]))}
            ages = {r["creator"].strip().casefold(): r["age"] for r in recent_rows}
            leads = Counter(
                r["creator"].strip().casefold()
                for r in recent_rows
                if r["position"] <= 5
            )
            openings = Counter(
                r["reason"].split(" • ")[0]
                for r in recent_rows
                if r["position"] <= 2 and r["reason"].startswith("Repeated interest · ")
            )
            if neural:
                overlap_scores = (
                    vectors @ cached(db, [r["title"] for r in recent_rows]).T
                ).max(axis=1)
            for i, item in enumerate(pool):
                if works and work_key(item["title"]) in works:
                    item["recent_work"] = True
                creator = item["creator"].strip().casefold()
                item["creator_gap"] = ages.get(creator, 4)
                item["recent_leads"] = leads[creator]
                if home and item["id"] in home:
                    item["recent_openings"] = openings[home[item["id"]][1]]
                if neural:
                    item["recent_similarity"] = float(overlap_scores[i])
    excluded: set[str] = set()
    # Before any preference or activity, the catalogue has no familiar subjects.
    if (
        not topics
        and not db.execute(
            "SELECT 1 FROM videos UNION SELECT 1 FROM actions WHERE active=1 UNION SELECT 1 FROM preferences LIMIT 1"
        ).fetchone()
    ):
        exp = 100
    # Only candidates outside the grounded set can occupy discovery slots.
    novel_rows = [
        i
        for i, v in enumerate(pool)
        if not v.get("last_batch") and (not home or v["id"] not in home)
    ]
    guided = 0 < exp <= 50 and home is not None
    if targets(exp)["new"] and novel_rows:
        probes = [pool[i] for i in novel_rows]
        history = [
            r[0]
            for r in db.execute(
                "SELECT title FROM actions WHERE active=1 UNION SELECT title FROM videos"
            )
            if r[0]
        ]
        excluded.update(
            r[0] for r in db.execute("SELECT video FROM actions WHERE active=1")
        )
        if history:
            from .lexical import matrix as features

            # Even a low embedding score is not evidence of novelty when
            # the title explicitly names a watched or disliked subject.
            terms: set[str] = set()
            roots: set[str] = set()
            protected = {
                t
                for (t,) in db.execute(
                    "SELECT title FROM actions WHERE active=1 AND kind IN ('reject','less','block')"
                )
                if t
            }
            protected_terms = {pair for t in protected for pair in phrases(t)}
            protected_roots = {
                k
                for k, p in ROOTS.items()
                if any(p.search(normalized(t)) for t in protected)
            }
            for title in history:
                text = normalized(title)
                terms.update(phrases(title))
                roots.update(k for k, pattern in ROOTS.items() if pattern.search(text))
            for v in probes:
                text = normalized(v["title"])
                if not terms.isdisjoint(phrases(v["title"])) or any(
                    ROOTS[k].search(text) for k in roots
                ):
                    if (
                        guided
                        and neural
                        and protected_terms.isdisjoint(phrases(v["title"]))
                        and not any(ROOTS[k].search(text) for k in protected_roots)
                    ):
                        v["adjacent_angle"] = True
                    else:
                        excluded.add(v["id"])

            novel_rows = [i for i in novel_rows if pool[i]["id"] not in excluded]
            probes = [pool[i] for i in novel_rows]
            texts = [c["title"] for c in probes]
            matrix = features(history + texts, "novelty")
            for i in range(0, len(probes), 128):
                overlap = (
                    (
                        matrix[len(history) + i : len(history) + i + 128]
                        @ matrix[: len(history)].T
                    )
                    .max(axis=1)
                    .toarray()
                    .ravel()
                )
                excluded.update(
                    probes[i + j]["id"]
                    for j in np.flatnonzero(
                        overlap >= (0.44 if guided and neural else 0.32)
                    )
                )
            if neural and probes:
                probe_vectors = vectors[novel_rows]
                # Compare individual examples too. A cluster centre can lose a niche subject.
                for query, limit in [
                    (
                        "SELECT DISTINCT title FROM actions WHERE active=1 AND title!=''",
                        0.35,
                    ),
                    (
                        "SELECT title FROM videos JOIN events ON video=videos.id WHERE title!='' GROUP BY video ORDER BY max(stamp) DESC LIMIT 1500",
                        0.52,
                    ),
                ]:
                    titles = [r[0] for r in db.execute(query)]
                    # Output is English-only. Novelty also excludes familiar
                    # subjects watched in another language.
                    refs = cached(db, titles)
                    if len(refs):
                        for i in range(0, len(probes), 128):
                            scores = (probe_vectors[i : i + 128] @ refs.T).max(axis=1)
                            # A new angle on a regular channel is allowed below
                            # the open-discovery boundary. Never relax feedback,
                            # duplicate, lexical or unrelated-subject gates.
                            ceiling = limit
                            if guided and limit == 0.52:
                                ceiling = 0.66
                                for j in np.flatnonzero(
                                    (scores >= limit) & (scores < ceiling)
                                ):
                                    probes[i + j]["adjacent_angle"] = True
                            excluded.update(
                                probes[i + j]["id"]
                                for j in np.flatnonzero(scores >= ceiling)
                            )
    if exp < 100:
        prefs = settings(db)
        if prefs.less_often or prefs.rarely:
            pacing(db, pool, prefs.less_often, prefs.rarely)
    chosen = choose(
        pool,
        vectors,
        topics,
        familiar,
        bias,
        exp,
        neural,
        exposures,
        {"en"},
        excluded,
        home=home,
        gate=gate,
    )
    if sampled and len(chosen) < 15:
        return _refresh(db, rotate=rotate, window=0, gate=gate, memo=memo)
    if rotate and exp and len(chosen) < 15 and exposures:
        # Only after exhausting new creators. Never reuse a video in exploration.
        # A past impression alone is not a vote. Known and acted-on creators
        # stay excluded even if the impression is old.
        recent = Counter(
            r[0].strip().casefold()
            for r in db.execute(
                "SELECT creator FROM impressions JOIN candidates ON video=candidates.id WHERE batch>(SELECT max(batch)-20 FROM impressions)"
            )
        )
        if recent.keys() < exposures.keys():
            extra = choose(
                pool,
                vectors,
                topics,
                familiar,
                bias,
                exp,
                neural,
                recent,
                {"en"},
                excluded,
                older=set(exposures) - set(recent),
                home=home,
                gate=gate,
            )
            if len(extra) > len(chosen):
                chosen = extra
    batch = db.execute("SELECT coalesce(max(batch),0)+1 FROM impressions").fetchone()[0]
    db.executemany(
        "INSERT INTO impressions(batch,video,reason) VALUES(?,?,?)",
        [(batch, vid, reason) for vid, reason in chosen],
    )
    return len(chosen)
