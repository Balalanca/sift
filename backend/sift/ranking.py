import csv
import random
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .encoder import cached
from .model import NEURAL, adapted, load
from .selection import choose
from .takeout import ID
from .topics import english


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
    languages: Literal["en"] = "en"
    aliases: dict[str, str] = Field(default_factory=dict, max_length=150)
    suppress: str = Field(default="", max_length=500)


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
    db: sqlite3.Connection, current: bool = False, *, rotate: bool = False
) -> list[dict]:
    query = """SELECT c.* """
    if current:
        # Keep only the most recent batch, even when it contains fewer than 15 picks.
        query += """,i.reason,EXISTS(SELECT 1 FROM impressions old WHERE old.video=c.id AND old.batch<i.batch) AS returning_pick,i.batch=(SELECT max(batch) FROM impressions) AS latest,(SELECT story FROM origin WHERE video=c.id) story
        FROM candidates c JOIN (
            SELECT video,reason,batch,rowid AS position FROM impressions
            WHERE batch=(SELECT max(batch) FROM impressions)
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
    if current:
        query += " ORDER BY i.batch DESC,i.position"
    else:
        query += " AND c.id NOT IN (SELECT video FROM origin WHERE created<datetime('now','-28 days'))"
    s = settings(db)
    suppressed = [t.strip().casefold() for t in s.suppress.split(",") if t.strip()]
    rows = [
        dict(c)
        for c in db.execute(query)
        if c["creator"].strip().casefold() not in blocked
        if (s.shorts or not c["seconds"] or c["seconds"] > 180)
        and english(c["title"], c["language"] or "")
        and not any(t in c["title"].casefold() for t in suppressed)
    ]
    if current:
        if any(c["source"] != "starter" for c in rows):
            rows = [c for c in rows if c["source"] != "starter"]
        unique: dict[str, dict] = {}
        for c in rows:
            unique.setdefault(c["creator"].strip().casefold(), c)
        return list(unique.values())
    return rows


def refresh(db: sqlite3.Connection, *, rotate: bool = False) -> int:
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
    feedback = [
        (signals[k], title)
        for title, k in db.execute(
            "SELECT title,kind FROM actions WHERE active=1 ORDER BY id DESC LIMIT 1000"
        )
        if k in signals and english(title)
    ]
    bias: dict[str, float] = {}
    if feedback:
        # A small secondary index also covers explicit feedback outside the catalogue.
        from sklearn.feature_extraction.text import TfidfVectorizer

        texts = [c["title"] for c in pool] + [t for _, t in feedback]
        if any(t.strip() for t in texts):
            matrix = TfidfVectorizer(
                analyzer="char_wb", ngram_range=(2, 4), max_features=10000
            ).fit_transform(texts)
            delta = matrix[len(pool) :].T @ np.array([w for w, _ in feedback])
            bias = {
                c["id"]: float(value)
                for c, value in zip(pool, matrix[: len(pool)] @ delta, strict=True)
            }
    random.SystemRandom().shuffle(pool)
    neural = data["version"] == NEURAL
    if neural:
        vectors = cached(db, [v["title"] for v in pool])
    else:
        size = len(topics[0]["center"]) if topics else 1
        vectors = np.array(
            [vec.get(v["id"], [0.0] * size) for v in pool], dtype=np.float32
        )
    exposures = Counter(
        r[0].strip().casefold()
        for r in db.execute(
            "SELECT creator FROM impressions JOIN candidates ON video=candidates.id WHERE created>datetime('now','-90 days')"
        )
    )
    excluded: set[str] = set()
    # Before any preference or activity, the catalogue has no familiar subjects.
    if (
        not topics
        and not db.execute(
            "SELECT 1 FROM videos UNION SELECT 1 FROM actions WHERE active=1 UNION SELECT 1 FROM preferences LIMIT 1"
        ).fetchone()
    ):
        exp = 100
    if exp:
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
            from sklearn.feature_extraction.text import HashingVectorizer

            texts = [c["title"] for c in pool]
            tf = HashingVectorizer(
                analyzer="char_wb",
                ngram_range=(3, 4),
                alternate_sign=False,
                dtype=np.float32,
            )
            matrix = tf.fit_transform(history + texts)
            for i in range(0, len(pool), 128):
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
                    pool[i + j]["id"] for j in np.flatnonzero(overlap >= 0.32)
                )
            if neural:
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
                    refs = cached(
                        db, [r[0] for r in db.execute(query) if english(r[0])]
                    )
                    if len(refs):
                        for i in range(0, len(pool), 128):
                            scores = (vectors[i : i + 128] @ refs.T).max(axis=1)
                            excluded.update(
                                pool[i + j]["id"]
                                for j in np.flatnonzero(scores >= limit)
                            )
    chosen = choose(
        pool, vectors, topics, familiar, bias, exp, neural, exposures, {"en"}, excluded
    )
    batch = db.execute("SELECT coalesce(max(batch),0)+1 FROM impressions").fetchone()[0]
    db.executemany(
        "INSERT INTO impressions(batch,video,reason) VALUES(?,?,?)",
        [(batch, vid, reason) for vid, reason in chosen],
    )
    return len(chosen)
