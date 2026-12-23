"""Local latent semantic analysis and online spherical clustering."""

import json
import math
import sqlite3
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from . import encoder
from .communities import decorate, label_terms
from .topics import build_atlas, english, english_titles

VERSION = "lsa-2"
NEURAL = "MiniLM-int8-" + encoder.REVISION[:8]


def encode(titles: list[str], latent: bool = True) -> tuple[Any, Any, Any]:
    import numpy as np
    from sklearn.decomposition import TruncatedSVD
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.preprocessing import normalize

    v = TfidfVectorizer(
        max_features=12000,
        sublinear_tf=True,
        token_pattern=r"(?u)\b\w+\b",
        dtype=np.float32,
    )
    x = v.fit_transform(titles)
    k = min(64, min(x.shape) - 1)
    if latent and k >= 3:
        vectors = TruncatedSVD(k, random_state=42, n_iter=5).fit_transform(x)
    elif x.shape[1] <= 128:
        vectors = x.toarray()
    else:
        from sklearn.random_projection import SparseRandomProjection

        vectors = SparseRandomProjection(
            n_components=64, dense_output=True, random_state=42
        ).fit_transform(x)
    return normalize(vectors), x, v.get_feature_names_out()


def cluster(vectors: Any, weights: Any, threshold: float = 0.32) -> tuple[Any, Any]:
    import numpy as np
    from sklearn.preprocessing import normalize

    sums = np.zeros((min(128, len(vectors)), vectors.shape[1]), dtype=np.float32)
    centers = sums.copy()
    count = 0
    labels = []
    for vector, w in zip(vectors, weights, strict=True):
        sims = centers[:count] @ vector
        j = int(sims.argmax()) if count else 0
        if count == 0 or (sims[j] < threshold and count < len(sums)):
            j = count
            count += 1
        elif sims[j] < 0.08:
            labels.append(-1)
            continue
        sums[j] += vector * w
        centers[j] = sums[j] / max(float(np.linalg.norm(sums[j])), 1e-8)
        labels.append(j)
    return np.asarray(labels), normalize(sums[:count])


def rebuild(
    db: sqlite3.Connection, progress: Callable[[str], None] = lambda _: None
) -> dict:
    import numpy as np
    from threadpoolctl import threadpool_limits

    now = datetime.now(UTC)
    rows = db.execute(
        """SELECT video id,title,stamp,creator FROM events JOIN videos ON video=videos.id WHERE title!='' ORDER BY stamp DESC"""
    )
    mass: dict[str, list[float]] = {}
    titles = {}
    periods: dict[str, dict[str, int]] = {}
    observations = []
    progress("Selecting English titles")
    with threadpool_limits(limits=1):
        screened = [r for r in rows if english(r[1])]
    for vid, title, stamp, creator in screened:
        observations.append((vid, title, creator or "", stamp))
        titles[vid] = title
        months = periods.setdefault(vid, {})
        months[stamp[:7]] = months.get(stamp[:7], 0) + 1
        age = max(0, (now - datetime.fromisoformat(stamp)).days)
        m = mass.setdefault(vid, [0.0, 0.0, 0.0, float(age), float(age)])
        m[0] += 0.06 + 0.34 * 2 ** (-age / 365) + 0.60 * 2 ** (-age / 30)
        m[1] += 1
        m[2] += age <= 30
        m[4] = max(m[4], age)
    total = len(titles)
    # Keep the latest titles and stratify older observations across the full date range.
    if total > 6000:
        keys = list(titles)
        keep = keys[:1500] + [
            keys[j] for j in np.linspace(1500, total - 1, 4500, dtype=int)
        ]
        titles = {k: titles[k] for k in keep}
        mass = {k: mass[k] for k in keep}
    n = len(titles)
    neural = encoder.installed()
    vectors = None
    if neural and n:
        try:
            vectors = encoder.cached(db, list(titles.values()), progress)
        except (ImportError, RuntimeError, ValueError, OSError):
            neural = False
    if not neural:
        for vid, title, language in db.execute(
            "SELECT id,title,language FROM candidates ORDER BY id"
        ):
            if english(title, language or ""):
                titles.setdefault(vid, title)
    result: dict = dict(
        version=NEURAL if neural else VERSION,
        created=now.isoformat(),
        interests=[],
        vectors={},
        atlas=build_atlas(observations, now),
        sample=n,
        total=total,
    )
    if n:
        with threadpool_limits(limits=1):
            from collections import Counter

            result["languages"] = {"en": n}
            progress("Clustering interests")
            if neural:
                from sklearn.feature_extraction.text import TfidfVectorizer

                v = TfidfVectorizer(
                    max_features=12000, token_pattern=r"(?u)\b\w+\b", dtype=np.float32
                )
                x = v.fit_transform(titles.values())
                terms = v.get_feature_names_out()
            else:
                vectors, x, terms = encode(list(titles.values()))
            assert vectors is not None
            measures = np.array(list(mass.values()))
            weights = np.log1p(measures[:, 0])
            labels, centers = cluster(vectors[:n], weights, 0.48 if neural else 0.32)
            result["vectors"] = (
                {}
                if neural
                else {
                    v: vec.round(5).tolist()
                    for v, vec in zip(titles, vectors, strict=True)
                }
            )
            video_ids = list(mass)
            global_counts = x[:n].getnnz(axis=0)
            for i, center in enumerate(centers):
                mask = labels == i
                _, support, recent, age, oldest = measures[mask].T
                label = label_terms(x[:n], terms, mask, global_counts)
                timeline: Counter[str] = Counter()
                for j in np.flatnonzero(mask):
                    timeline.update(periods[video_ids[j]])
                state = (
                    "Dormant"
                    if age.min() > 180
                    else "Provisional"
                    if len(age) == 1
                    else "Temporary"
                    if oldest.max() - age.min() <= 7 and age.min() > 30
                    else "Emerging"
                    if recent.sum() > support.sum() / 2
                    else "Established"
                )
                result["interests"].append(
                    dict(
                        label=label or "Other",
                        strength=float(np.sqrt(weights[mask].sum())),
                        support=int(support.sum()),
                        recent=int(recent.sum()),
                        confidence=float(len(age) / (len(age) + 4)),
                        state=state,
                        months=dict(sorted(timeline.items())),
                        lastDays=int(age.min()),
                        spanDays=int(oldest.max() - age.min()),
                        links=[],
                        center=center.tolist(),
                    )
                )
    result["schema"] = 4
    result["training"] = {
        "encoder": encoder.REVISION if neural else VERSION,
        "max_titles": 6000,
        "max_prototypes": 128,
        "cluster_threshold": 0.48 if neural else 0.32,
        "half_life_days": [30, 365],
        "import_id": db.execute("SELECT max(id) FROM imports").fetchone()[0],
        "catalogue_size": db.execute("SELECT count(*) FROM candidates").fetchone()[0],
        "replay": "Run local replay on demand in Settings",
    }
    decorate(result["interests"], neural)
    result["stats"] = stats(db)
    db.execute("INSERT OR REPLACE INTO snapshot VALUES(1,?)", (json.dumps(result),))
    summarize(db, result)
    return result


def valid_profile(data: dict, *, full: bool) -> bool:
    """Check decoded artifacts before using their arrays or rendering labels."""
    if (
        not isinstance(data, dict)
        or data.get("schema") != 4
        or not isinstance(data.get("atlas"), list)
        or not isinstance(data.get("stats"), dict)
    ):
        return False
    if data.get("version") not in (VERSION, NEURAL):
        return False
    if not isinstance(data.get("created"), str) or any(
        type(data["stats"].get(k)) is not int for k in ("events", "videos", "creators")
    ):
        return False
    if "training" in data:
        training = data["training"]
        if (
            not isinstance(training, dict)
            or not isinstance(training.get("encoder"), str)
            or type(training.get("max_titles")) is not int
        ):
            return False
    topics = data.get("interests")
    if not isinstance(topics, list) or len(topics) > 160:
        return False
    width = 384 if data["version"] == NEURAL else None

    def vector(v: object) -> bool:
        nonlocal width
        if not isinstance(v, list) or not v or len(v) > 384:
            return False
        if width is None:
            width = len(v)
        return len(v) == width and all(
            type(x) in (float, int) and -1.01 <= x <= 1.01 for x in v
        )

    for t in topics:
        if (
            not isinstance(t, dict)
            or not isinstance(t.get("label"), str)
            or not isinstance(t.get("state"), str)
        ):
            return False
        strength = t.get("strength")
        if (
            not isinstance(strength, (float, int))
            or isinstance(strength, bool)
            or not 0 <= strength < math.inf
        ):
            return False
        if type(t.get("support")) is not int or not isinstance(
            t.get("months", {}), dict
        ):
            return False
        if not full and "center" in t:
            return False
        links = t.get("links")
        if not isinstance(links, list) or not all(
            type(j) is int and 0 <= j < len(topics) for j in links
        ):
            return False
        if full and (
            not vector(t.get("center")) or type(t.get("confidence")) not in (float, int)
        ):
            return False
    return not full or (
        isinstance(data.get("vectors"), dict)
        and all(vector(v) for v in data["vectors"].values())
    )


def load(db: sqlite3.Connection) -> dict:
    row = db.execute("SELECT payload FROM snapshot").fetchone()
    if row:
        try:
            data = json.loads(row[0])
            if not valid_profile(data, full=True):
                return rebuild(db)
            if data.get("version") == VERSION or (
                data.get("version") == NEURAL and encoder.verified()
            ):
                return data
        except (ValueError, AttributeError, RecursionError):
            pass
    return rebuild(db)


def adapted(db: sqlite3.Connection, data: dict) -> list[dict]:
    """Derive a reversible, bounded profile overlay without reclustering history."""
    import numpy as np

    topics = [dict(t) for t in data["interests"]]
    if data["version"] != NEURAL:
        return topics
    rows = list(
        db.execute("""SELECT video,title,kind FROM actions WHERE active=1
      AND kind IN ('more','worth','less') AND video NOT IN
      (SELECT video FROM actions WHERE active=1 AND kind='reject')
      ORDER BY id DESC LIMIT 200""")
    )
    accepted = english_titles(db, [r["title"] for r in rows])
    rows = [row for row in rows if row["title"] in accepted]
    if not rows:
        return topics
    vectors = encoder.cached(db, [r["title"] for r in rows])
    seen = set()
    # Keep one signal per video, applying the surviving votes in chronological order.
    selected = []
    for row, vec in zip(rows, vectors, strict=True):
        if row["video"] not in seen:
            selected.append((row, vec))
            seen.add(row["video"])
    for row, vec in reversed(selected):
        sims = [float(vec @ np.asarray(t["center"], dtype=np.float32)) for t in topics]
        weight = {"more": 0.28, "worth": 0.15, "less": -0.2}[row["kind"]]
        if max(sims, default=0) < 0.48:
            if weight > 0 and len(topics) < 160:
                topics.append(
                    dict(
                        label=" ".join(row["title"].split()[:4])[:45],
                        strength=0.35,
                        support=0,
                        recent=0,
                        confidence=0.15,
                        state="Provisional",
                        links=[],
                        center=vec.tolist(),
                        votes=1,
                    )
                )
            continue
        t = topics[int(np.argmax(sims))]
        t["votes"] = t.get("votes", 0) + (1 if weight > 0 else -1)
        t["strength"] = max(0.1, t["strength"] + weight)
        t["confidence"] = min(1, max(0.05, t["confidence"] + weight * 0.4))
        if weight > 0:
            center = np.asarray(t["center"]) + vec * weight
            t["center"] = (center / np.linalg.norm(center)).tolist()
            if t["votes"] >= 2 and t["state"] in ("Dormant", "Provisional"):
                t["state"] = "Emerging"
    return decorate(topics, True)


def summarize(db: sqlite3.Connection, data: dict | None = None) -> None:
    if data is None:
        data = load(db)
    topics = adapted(db, data)
    result = {k: v for k, v in data.items() if k not in ("interests", "vectors")}
    result["interests"] = [
        {k: v for k, v in t.items() if k != "center"} for t in topics
    ]
    db.execute("INSERT OR REPLACE INTO summary VALUES(1,?)", (json.dumps(result),))


def public_profile(db: sqlite3.Connection) -> dict:
    row = db.execute("SELECT payload FROM summary").fetchone()
    if row:
        try:
            result = json.loads(row[0])
            if valid_profile(result, full=False):
                return result
        except (ValueError, RecursionError):
            pass
    if db.execute("SELECT 1 FROM snapshot").fetchone():
        summarize(db)
        return json.loads(db.execute("SELECT payload FROM summary").fetchone()[0])
    return {"stats": stats(db)}


def stats(db: sqlite3.Connection) -> dict:
    result = dict(
        db.execute(
            """SELECT count(*) events,count(distinct video) videos,count(distinct nullif(creator,'')) creators,min(stamp) first,max(stamp) last FROM events JOIN videos ON video=videos.id"""
        ).fetchone()
    )
    result["months"] = dict(
        db.execute("SELECT substr(stamp,1,7),count(*) FROM events GROUP BY 1")
    )
    result["repeated"] = db.execute(
        "SELECT count(*) FROM (SELECT video FROM events GROUP BY video HAVING count(*)>1)"
    ).fetchone()[0]
    result["top_creator_share"] = db.execute(
        "SELECT count(*) FROM events JOIN videos ON videos.id=video WHERE creator!='' GROUP BY creator ORDER BY count(*) DESC LIMIT 1"
    ).fetchone()
    result["top_creator_share"] = (
        result["top_creator_share"][0] / result["events"]
        if result["top_creator_share"]
        else 0
    )
    return result
