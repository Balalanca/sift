"""Private, read-only chronological replay. Only aggregates leave this process."""

import sqlite3

from . import encoder
from .model import cluster
from .topics import english


def replay(db: sqlite3.Connection) -> dict:
    import numpy as np
    from threadpoolctl import threadpool_limits

    count = db.execute("SELECT count(*) FROM events").fetchone()[0]
    if count < 30:
        return {"message": "Import at least 30 viewing events to run a replay."}
    cut = db.execute(
        "SELECT stamp FROM events ORDER BY stamp LIMIT 1 OFFSET ?", (int(0.8 * count),)
    ).fetchone()[0]
    prior = list(
        db.execute(
            """SELECT video,title FROM events JOIN videos ON videos.id=events.video
    WHERE stamp<? AND title!='' GROUP BY video ORDER BY max(stamp) DESC LIMIT 1000""",
            (cut,),
        )
    )
    future = {
        r[0]
        for r in db.execute(
            """SELECT DISTINCT video FROM events WHERE stamp>=?
    AND video NOT IN (SELECT video FROM events WHERE stamp<?)""",
            (cut, cut),
        )
    }
    candidates = list(
        db.execute(
            """SELECT id,title,language FROM candidates WHERE id NOT IN
   (SELECT video FROM events WHERE stamp<?) ORDER BY id LIMIT 2000""",
            (cut,),
        )
    )
    prior = [r for r in prior if english(r[1])]
    candidates = [r for r in candidates if english(r[1], r[2] or "")]
    if not future or not prior:
        return {
            "message": "The time split needs earlier titles and new videos watched later."
        }
    labels = np.array([v[0] in future for v in candidates], dtype=bool)
    result = {
        "cut": cut[:10],
        "held": len(future),
        "matched": int(labels.sum()),
        "size": len(candidates),
    }
    if labels.sum() < 3 or len(candidates) <= 15:
        return {
            **result,
            "message": "Too few overlapping videos or candidates for a meaningful ranking comparison.",
        }
    if not encoder.installed():
        return {
            **result,
            "message": "The local model is required for ranking replay.",
        }
    # A fixed pretrained encoder cannot learn from the later interactions. No active feedback is used.
    with threadpool_limits(limits=1):
        x = encoder.cached(db, [r[1] for r in prior])
        y = encoder.cached(db, [r[1] for r in candidates])
        _, centers = cluster(x, np.ones(len(x)), 0.48)
        scores = {"single": y @ x.mean(axis=0), "multiple": (y @ centers.T).max(axis=1)}
        result["expected"] = 15 / len(labels)
        for key, score in scores.items():
            hits = labels[np.argsort(-score, kind="stable")[:15]]
            result[key] = float(hits.sum() / labels.sum())
    return result
