"""Familiar picks require observed evidence, separate from novelty scoring."""

import re
import sqlite3
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from threading import Lock

from .encoder import cached
from .topics import MUSIC, ROOTS, SUBJECTS, english_titles, normalized


def recurring(db: sqlite3.Connection) -> dict[str, tuple[int, int, int]]:
    # Count distinct videos and days, not loops or a single binge.
    return {
        channel: (videos, days, age)
        for channel, videos, days, age in db.execute("""
        SELECT l.channel,count(distinct v.id),count(distinct substr(e.stamp,1,10)),
               CAST(max(0,julianday('now')-max(julianday(e.stamp))) AS INTEGER) age
        FROM creator_links l JOIN videos v ON v.id=l.video JOIN events e ON e.video=v.id
        WHERE julianday(e.stamp)>=julianday('now')-90
        AND v.id NOT IN (
           SELECT video FROM actions WHERE active=1 AND video IS NOT NULL
           AND kind IN ('reject','less','block')
        )
        AND l.channel NOT IN (
           SELECT x.channel FROM creator_links x JOIN videos y ON y.id=x.video
           JOIN actions a ON lower(trim(a.creator))=lower(trim(y.creator))
           WHERE a.active=1 AND a.kind IN ('block','less')
        )
        GROUP BY l.channel HAVING count(distinct v.id)>=2
        AND count(distinct substr(e.stamp,1,10))>=2 AND age<=45
        ORDER BY count(distinct substr(e.stamp,1,10))*1.0/(7+age) DESC
    """)
    }


@lru_cache(maxsize=16384)
def subject_root(title: str) -> str:
    text = normalized(title)
    return next(
        (name.casefold() for name, pattern in ROOTS.items() if pattern.search(text)), ""
    )


def channel_tiers(
    db: sqlite3.Connection, pool: list[dict], affinity: dict[str, float] | None = None
) -> dict[str, int]:
    """Recent watch = 1. Four videos over three days with a recent visit = 2."""
    stats: dict[tuple[str, str], tuple[set[str], set[str], int]] = {}
    subject_days: dict[tuple[str, str], dict[str, set[str]]] = {}
    for vid, creator, channel, day, age, title in db.execute("""
        SELECT v.id,v.creator,l.channel,substr(e.stamp,1,10),
        CAST(max(0,julianday('now')-julianday(e.stamp)) AS INTEGER), v.title
        FROM videos v JOIN events e ON e.video=v.id
        LEFT JOIN creator_links l ON l.video=v.id
        WHERE julianday(e.stamp)>=julianday('now')-90
        AND v.id NOT IN (
           SELECT video FROM actions WHERE active=1 AND video IS NOT NULL
           AND kind IN ('reject','less','block')
        )
    """):
        for key in [("id", channel), ("name", (creator or "").strip().casefold())]:
            if not key[1]:
                continue
            videos, days, last = stats.setdefault(key, (set(), set(), 90))
            videos.add(vid)
            days.add(day)
            stats[key] = (videos, days, min(last, age))
            if title and (tag := subject_root(title)):
                subject_days.setdefault(key, {}).setdefault(tag, set()).add(day)
    links = dict(
        db.execute(
            "SELECT video,channel FROM public_links UNION ALL SELECT video,channel FROM creator_links"
        )
    )
    # For spacing only, remember specialized channels whose titles may
    # omit the subject (e.g. a tournament final named after its players).
    recurring_topics = {}
    for key, counts in subject_days.items():
        topic = max(counts, key=lambda t: (len(counts[t]), t))
        if len(counts[topic]) >= 2 and len(counts[topic]) >= 0.4 * len(stats[key][1]):
            recurring_topics[key] = topic
    tiers = {}
    for v in pool:
        channel = links.get(v["id"])
        key = ("id", channel) if channel else ("name", v["creator"].strip().casefold())
        if key in stats:
            videos, days, last = stats[key]
            if last <= 45:
                if key in recurring_topics:
                    v["channel_subject"] = recurring_topics[key]
                if affinity is not None:
                    # Favor repeated visits over many clicks in one sitting.
                    frequency = min(1.0, (len(days) - 1) / 6)
                    affinity[v["id"]] = (0.25 + 0.75 * frequency) * 2 ** (-last / 30)
                tiers[v["id"]] = (
                    2 if len(videos) >= 4 and len(days) >= 3 and last <= 30 else 1
                )
    return tiers


def pending(db: sqlite3.Connection, now: int, limit: int) -> list[str]:
    if not limit:
        return []
    due = dict(db.execute("SELECT channel,due FROM creator_checks"))
    return sorted(
        (c for c in recurring(db) if due.get(c, 0) <= now), key=lambda c: due.get(c, 0)
    )[:limit]


# Shared formats do not establish an interest, even when frequently watched.
FORMAT = set(
    "official video music live audio lyrics lyric song cover episode remix remastered full version reaction review tutorial guide world best shorts feat highlights trailer interview podcast part original news latest explained free gameplay channel today compilation movie youtube series".split()
)


@lru_cache(maxsize=32768)
def phrases(title: str) -> frozenset[str]:
    from .stop_words import ENGLISH_STOP_WORDS

    def meaningful(word: str) -> bool:
        return (
            len(word) >= 3
            and word.isalpha()
            and word not in FORMAT
            and word not in ENGLISH_STOP_WORDS
        )

    # Keep recurring credits intact. Never join the last word of a name
    # to the first word of a track across the separator.
    parts = re.split(r"\s+[-–—]\s+", title)
    names = set()
    for i, part in enumerate(parts):
        words = normalized(part).split()
        if (
            i == 0
            and len(parts) > 1
            and 2 <= len(words) <= 5
            and len(set(filter(meaningful, words))) >= 2
        ):
            names.add(" ".join(words))
        names.update(
            a + " " + b
            for a, b in zip(words, words[1:], strict=False)
            if meaningful(a) and meaningful(b)
        )
    return frozenset(names)


@lru_cache(maxsize=16384)
def work_key(title: str) -> tuple[str, str] | None:
    """Match credited tracks across common mixes and behind-the-scenes clips."""
    parts = re.split(r"\s+[-–—]\s+", title, maxsplit=1)
    if len(parts) != 2:
        return None
    artist, work = parts
    work = re.split(r"\s*[|(\[]", work)[0]
    work = re.sub(r"^the making of\s+", "", work, flags=re.I)
    work = re.sub(
        r"\s+(?:official (?:video|audio)|lyrics|remix|live)$", "", work, flags=re.I
    )
    name = normalized(work)
    if not name or not normalized(artist):
        return None
    return normalized(artist), name


@lru_cache(maxsize=16384)
def announcement(title: str) -> bool:
    """Short, generic stream notices provide little evidence of a subject."""
    text = normalized(title)
    return (
        len(text.split()) <= 7
        and len(keywords(text) - {"going", "starting", "stream", "starts"}) <= 1
        and bool(
            re.search(
                r"\b(tonight|going live|live now|join me|we re live|starting soon|stream starts)\b",
                text,
            )
        )
    )


def keywords(text: str) -> set[str]:
    from .stop_words import ENGLISH_STOP_WORDS

    return {
        w
        for w in text.split()
        if len(w) >= 5
        and (w.isalpha() or re.fullmatch(r"[a-z]{4,}\d{1,4}", w))
        and w.rstrip("0123456789") not in FORMAT
        and w.rstrip("0123456789")
        not in {
            "level",
            "ranked",
            "attempt",
            "setup",
            "tonight",
            "playing",
            "played",
            "watching",
            "watched",
            "tried",
            "trying",
            "making",
            "getting",
            "reacts",
            "reacting",
            "finally",
            "crazy",
            "insane",
            "happened",
            "actually",
            "update",
            "challenge",
        }
        and w not in ENGLISH_STOP_WORDS
    }


@lru_cache(maxsize=32768)
def subject_tags(
    title: str, patterns: tuple[str, ...], neural: bool
) -> tuple[str, ...]:
    text = normalized(title)
    tags = [k for k in patterns if ROOTS[k].search(text)]
    tags.extend(sorted(phrases(title), key=lambda x: (-len(x), x)))
    if neural:
        tags.extend(sorted(keywords(text)))
    return tuple(tags)


def series_matches(db: sqlite3.Connection, pool: list[dict]) -> None:
    """Compare eligible titles with two distinct examples from their own creator."""
    from heapq import nlargest

    from .lexical import matrix as features

    if not pool:
        return
    history = list(
        db.execute("""
        SELECT title,lower(creator) FROM videos JOIN events ON video=id
        WHERE julianday(stamp)>=julianday('now')-90 AND title!='' AND creator!='' AND id NOT IN (
            SELECT video FROM actions WHERE active=1 AND kind IN ('reject','less','block') AND video IS NOT NULL
        ) GROUP BY title,lower(creator) ORDER BY max(stamp) DESC LIMIT 1500
    """)
    )
    channels: dict[str, list[int]] = defaultdict(list)
    for i, (_, name) in enumerate(history):
        channels[name.strip().casefold()].append(i)
    candidates = [v for v in pool if v["creator"].strip().casefold() in channels]
    if not candidates:
        return
    # Bound memory even for a large import. Never materialize the full
    # catalogue-by-history matrix. Ignore titles made solely of stop words.
    titles = [r[0] for r in history] + [v["title"] for v in candidates]
    matrix = features(titles, "series")
    refs = matrix[: len(history)].T
    for start in range(0, len(candidates), 64):
        batch = candidates[start : start + 64]
        offset = len(history) + start
        scores = (matrix[offset : offset + len(batch)] @ refs).toarray()
        for row, v in zip(scores, batch, strict=True):
            matches = row[channels[v["creator"].strip().casefold()]]
            v["series_match"] = float(sum(nlargest(2, matches))) / 2


class EvidenceCache:
    """One bounded, disposable snapshot per engine. No titles or IDs as keys."""

    def __init__(self) -> None:
        self.lock = Lock()
        self.profile = b""
        self.entries: dict[bytes, tuple[float, str] | None] = {}

    def clear(self) -> None:
        with self.lock:
            self.profile = b""
            self.entries = {}


def evidence(
    db: sqlite3.Connection,
    pool: list[dict],
    neural: bool,
    trusted: set[str] | None = None,
    memo: EvidenceCache | None = None,
) -> dict[str, tuple[float, str]]:

    watched = list(
        db.execute("""SELECT v.id,title,creator,substr(max(stamp),1,10) day,
        CAST(max(0,julianday('now')-max(julianday(stamp))) AS INTEGER) age
        FROM videos v JOIN events e ON e.video=v.id
        WHERE julianday(stamp)>=julianday('now')-90 AND title!=''
        AND NOT EXISTS (SELECT 1 FROM actions a WHERE a.video=v.id
            AND a.active=1 AND a.kind IN ('reject','less','block'))
        GROUP BY v.id ORDER BY day DESC LIMIT 1500""")
    )
    negatives = list(
        db.execute(
            "SELECT title,creator,kind FROM actions WHERE active=1 AND kind IN ('reject','less','block') ORDER BY id DESC"
        )
    )
    disliked = {
        c.strip().casefold()
        for _, c, kind in negatives
        if c and kind in ("less", "block")
    }
    positives = [
        r[0]
        for r in db.execute(
            "SELECT DISTINCT title FROM actions WHERE active=1 AND kind IN ('worth','more') AND video NOT IN (SELECT video FROM actions WHERE active=1 AND kind IN ('less','reject')) ORDER BY id DESC LIMIT 100"
        )
        if r[0]
    ]
    by_subject: dict[str, list[int]] = defaultdict(list)
    refs: list[str] = []
    by_creator: dict[str, list[int]] = defaultdict(list)
    dates = []
    ages = []
    accepted = english_titles(db, [r[1] for r in watched])
    reused: dict[str, tuple[float, str]] = {}
    keys: dict[str, bytes] = {}
    profile = b""
    if neural and memo is not None:
        # Include the effective day ages, language decisions and active votes.
        # Only the eligibility score is reusable. Rotation and final ordering
        # are always recomputed against the latest impressions.
        profile = sha256(
            repr(
                (
                    [tuple(r) for r in watched],
                    sorted(accepted),
                    [tuple(r) for r in negatives],
                    positives,
                )
            ).encode()
        ).digest()
        with memo.lock:
            entries = memo.entries if memo.profile == profile else {}
        missing = []
        for item in pool:
            vid = item["id"]
            regular = trusted is not None and vid in trusted
            key = sha256(
                repr(
                    (
                        vid,
                        item["title"],
                        item["creator"],
                        regular,
                        regular and bool(item.get("offered_creator")),
                        trusted is not None and bool(item.get("recent_channel")),
                    )
                ).encode()
            ).digest()
            keys[vid] = key
            if key not in entries:
                missing.append(item)
            else:
                hit = entries[key]
                if hit is not None:
                    reused[vid] = hit
        if not missing:
            return reused
        pool = missing
    rejected = {normalized(t) for t, _, _ in negatives if t}
    seen_titles: set[str] = set()
    for _, title, creator, day, age in watched:
        name = (creator or "").strip().casefold()
        if (
            name in disliked
            or title not in accepted
            or normalized(title) in rejected
            or normalized(title) in seen_titles
        ):
            continue
        seen_titles.add(normalized(title))
        i = len(refs)
        refs.append(title)
        if name:
            by_creator[name].append(i)
        dates.append(day)
        ages.append(age)
        text = normalized(title)
        for label, pat in ROOTS.items():
            if pat.search(text):
                by_subject[label].append(i)
        for phrase in phrases(title) | (keywords(text) if neural else set()):
            by_subject[phrase].append(i)

    def established(ids: list[int]) -> bool:
        return (
            len(ids) >= 2 and ages[ids[0]] <= 45 and len({dates[i] for i in ids}) >= 2
        )

    subjects = {k: ids for k, ids in by_subject.items() if established(ids)}
    boosts = {
        tag: 0.18 * 2 ** (-ages[ids[0]] / 14)
        + min(0.20, len({dates[k] for k in ids}) * 0.04)
        for tag, ids in subjects.items()
    }
    patterns = tuple(k for k in ROOTS if k in subjects)
    # A tag requires its first word to appear, including artist credits
    # and alternatives in the topic dictionary. Always fall back to the full
    # matcher for future patterns that are not plain word alternatives.
    starts = {k.split()[0] for k in subjects if k not in ROOTS}
    simple = True
    for topic in patterns:
        alternatives = MUSIC[topic] if topic in MUSIC else SUBJECTS[topic][0]
        if not re.fullmatch(r"[a-z0-9 &|]+", alternatives):
            simple = False
            break
        starts.update(part.split()[0] for part in alternatives.split("|"))
    # Only compare candidates to evidence for the same specific subject.
    result: dict[str, tuple[float, str]] = {}
    checks = []
    anchored: dict[str, list[int]] = {}
    for v in pool:
        vid = v["id"]
        name = v["creator"].strip().casefold()
        clean = normalized(v["title"])
        if name in disliked or clean in rejected:
            continue
        if trusted and vid in trusted:
            result[vid] = (0.79, "From a channel you watch often")
        tags = []
        if not simple or "&" in clean or not starts.isdisjoint(clean.split()):
            tags = [
                k for k in subject_tags(v["title"], patterns, neural) if k in subjects
            ]
        # A returning series may have no exact subject tag. Require the
        # actual known channel, two distinct recent days and two close titles.
        if (
            neural
            and trusted is not None
            and v.get("recent_channel")
            and vid not in result
        ):
            examples = by_creator.get(name, [])
            if established(examples):
                anchored[vid] = examples
        if tags or positives or vid in anchored:
            checks.append((vid, v["title"], tags))
    if checks:
        if neural:
            # Compare only tagged or channel-anchored rows against the history.
            history = cached(db, refs)
            likes = cached(db, positives)
            vectors = cached(db, [v[1] for v in checks])
        for start in range(0, len(checks), 256):
            if neural:
                batch = vectors[start : start + 256]
                if positives:
                    liked_scores = (batch @ likes.T).max(axis=1)
                tagged = [
                    j
                    for j, (key, _, tags) in enumerate(checks[start : start + 256])
                    if tags or key in anchored
                ]
                scores = batch[tagged] @ history.T
                sim = dict(zip(tagged, scores, strict=True))
            for j, (vid, title, tags) in enumerate(checks[start : start + 256]):
                if vid in anchored:
                    examples = anchored[vid]
                    first = max(examples, key=lambda k: sim[j][k])
                    second_score = max(
                        float(sim[j][k]) for k in examples if dates[k] != dates[first]
                    )
                    top_score = float(sim[j][first])
                    if 0.60 <= top_score < 0.92 and second_score >= 0.52:
                        result[vid] = (
                            0.65 + 0.20 * second_score,
                            "Repeated interest · Familiar series",
                        )
                    elif 0.40 <= top_score < 0.92 and second_score >= 0.25:
                        # Two independent signals can establish a familiar
                        # topic even when the titles use different wording.
                        # Require the same named subject from this creator
                        # on two recent days, not a lone keyword or a vote.
                        for tag in tags:
                            named = tag in ROOTS
                            if not named and " " not in tag and len(tag) < 7:
                                continue
                            floor = 0.25 if named else 0.34
                            origin = [
                                i
                                for i in examples
                                if i in subjects[tag] and sim[j][i] >= floor
                            ]
                            if established(origin) and max(
                                sim[j][i] for i in origin
                            ) >= (0.40 if named else 0.45):
                                result[vid] = (
                                    0.62 + 0.16 * second_score,
                                    f"Repeated interest · {tag}"
                                    if named
                                    else "Repeated interest · Familiar series",
                                )
                                break
                if positives and neural:
                    liked = float(liked_scores[j])
                    if liked >= 0.75:
                        result[vid] = (
                            1.15 + 0.35 * liked,
                            "Close to a video you rated positively",
                        )
                for tag in tags:
                    ids = subjects[tag]
                    if neural:
                        order = sorted(ids, key=lambda i: -sim[j][i])
                        first = order[0]
                        second = next(i for i in order if dates[i] != dates[first])
                        top = float(sim[j][first])
                        runner = float(sim[j][second])
                        if tag.islower() and " " not in tag:
                            # Single terms need stronger agreement than named subjects.
                            if len(ids) < 3 or top < 0.64 or runner < 0.56:
                                continue
                        if top < 0.59 or runner < 0.55:
                            continue
                        score = 0.68 * top + 0.32 * runner
                    else:
                        score = 0.6
                    weight = score + boosts[tag]
                    if weight > result.get(vid, (0, ""))[0]:
                        result[vid] = (weight, f"Repeated interest · {tag}")
    if neural and trusted and result:
        # Let subject evidence lead on first contact.
        # A channel can run several very different series. Reward titles
        # resembling more than one example of what was actually watched there.
        eligible = [
            v
            for v in pool
            if v["id"] in trusted
            and v.get("offered_creator")
            and v["id"] in result
            and len(by_creator.get(v["creator"].strip().casefold(), [])) >= 2
        ]
        if eligible:
            known = history if checks else cached(db, refs)
            candidates = cached(db, [v["title"] for v in eligible])
            for v, vector in zip(eligible, candidates, strict=True):
                key = v["id"]
                examples = by_creator[v["creator"].strip().casefold()]
                nearby = sorted(known[examples] @ vector, reverse=True)
                agreement = 0.6 * float(nearby[0]) + 0.4 * float(nearby[1])
                weight, reason = result[key]
                # Extremely close titles often represent alternate uploads.
                copy_penalty = max(0.0, float(nearby[0]) - 0.87) * 5
                result[key] = (weight + 0.35 * (agreement - 0.5) - copy_penalty, reason)
    if negatives and result and neural:
        bad = cached(db, [t for t, _, _ in negatives if t][:500])
        if len(bad):
            items = [v for v in pool if v["id"] in result]
            sims = cached(db, [v["title"] for v in items]) @ bad.T
            for item, similarity in zip(items, sims.max(axis=1), strict=True):
                key = item["id"]
                if similarity >= 0.69:
                    result.pop(key, None)
                elif similarity > 0.48:
                    weight, reason = result[key]
                    result[key] = (weight - 4.0 * (float(similarity) - 0.48), reason)
    if neural and memo is not None:
        result.update(reused)
        if len(keys) <= 30000:
            snapshot = {key: result.get(vid) for vid, key in keys.items()}
            with memo.lock:
                memo.profile, memo.entries = profile, snapshot
    return result
