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
    exploration: int = Field(default=70, ge=0, le=100)
    shorts: bool = False
    thumbnails: bool = True
    languages: str = Field(default="", max_length=200)
    suppress: str = Field(default="", max_length=500)


def settings(db: sqlite3.Connection) -> Settings:
    row = db.execute("SELECT payload FROM preferences").fetchone()
    return Settings.model_validate_json(row[0]) if row else Settings()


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


def available(db: sqlite3.Connection, current: bool = False) -> list[dict]:
    query = """SELECT c.* """
    if current:
        query += ",i.reason,(SELECT story FROM origin WHERE video=c.id) story FROM candidates c JOIN impressions i ON c.id=i.video AND i.batch=(SELECT max(batch) FROM impressions) WHERE 1"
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
        query += " ORDER BY i.rowid"
    else:
        query += " AND c.id NOT IN (SELECT video FROM origin WHERE created<datetime('now','-28 days'))"
    s = settings(db)
    languages = s.languages.lower().replace(",", " ").split()
    suppressed = [t.strip().casefold() for t in s.suppress.split(",") if t.strip()]
    return [
        dict(c)
        for c in db.execute(query)
        if c["creator"].strip().casefold() not in blocked
        if (s.shorts or not c["seconds"] or c["seconds"] > 180)
        and (not languages or not c["language"] or c["language"].lower() in languages)
        and not any(t in c["title"].casefold() for t in suppressed)
    ]


def refresh(db: sqlite3.Connection) -> int:
    import numpy as np

    data = load(db)
    topics = adapted(db, data)
    vec = data["vectors"]
    familiar = {
        r[0].casefold()
        for r in db.execute(
            "SELECT creator FROM videos UNION SELECT creator FROM actions WHERE active=1 AND kind IN ('worth','watched')"
        )
    }
    exp = settings(db).exploration
    signals = {"worth": 0.12, "more": 0.35, "less": -0.35, "save": 0.05}
    pool = available(db)
    if topics and any(c["source"] != "starter" for c in pool):
        pool = [c for c in pool if c["source"] != "starter"]
    if not pool:
        return 0
    feedback = [
        (signals[k], title)
        for title, k in db.execute(
            "SELECT title,kind FROM actions WHERE active=1 ORDER BY id DESC LIMIT 1000"
        )
        if k in signals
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
    languages = data.get("languages", {})
    total = sum(languages.values())
    preferred = (
        {
            key
            for key, count in languages.items()
            if total >= 12 and count / total >= 0.15
        }
        if not settings(db).languages.strip()
        else set()
    )
    chosen = choose(
        pool, vectors, topics, familiar, bias, exp, neural, exposures, preferred
    )
    batch = db.execute("SELECT coalesce(max(batch),0)+1 FROM impressions").fetchone()[0]
    db.executemany(
        "INSERT INTO impressions(batch,video,reason) VALUES(?,?,?)",
        [(batch, vid, reason) for vid, reason in chosen],
    )
    return len(chosen)
