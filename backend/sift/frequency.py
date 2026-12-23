"""Local topic pacing, independent of likes and Atlas membership."""

import re
import sqlite3
from collections import Counter

from .topics import normalized

TRACK = re.compile(
    r"\b(?:lyrics?|official (?:music )?(?:video|audio|visualizer)|remaster(?:ed)?|full album|music video|live at|acoustic version|concert|guitar solo)\b",
    re.I,
)
ARTIST = re.compile(r"(?:vevo$| - topic$|\b(?:music|tunes)$|\blyrics?\b)", re.I)


def key(text: str) -> str:
    return re.sub(r"(?<=[a-z]) (?=\d)", "", normalized(text))


def rules(less: str, rare: str) -> dict[str, int]:
    result = {}
    for text, limit in ((less, 3), (rare, 1)):
        for term in text.split(","):
            if name := key(term):
                result[name] = limit
    return result


def pacing(db: sqlite3.Connection, pool: list[dict], less: str, rare: str) -> None:
    limits = rules(less, rare)
    if not limits:
        return

    def matches(title: str, creator: str) -> set[str]:
        fields = (f" {key(title)} ", f" {key(creator)} ")
        tags = {
            name for name in limits if any(f" {name} " in field for field in fields)
        }
        if "music" in limits and (ARTIST.search(creator) or TRACK.search(title)):
            tags.add("music")
        return tags

    # A recurring series often omits its name from individual episodes.
    # Require multiple titles and a majority, never a single mention.
    active = {v["creator"].strip().casefold() for v in pool}
    totals: Counter[str] = Counter()
    counts: Counter[tuple[str, str]] = Counter()
    for title, creator in db.execute(
        "SELECT title,creator FROM candidates WHERE source!='starter'"
    ):
        if not title or not creator:
            continue
        name = creator.strip().casefold()
        if name not in active:
            continue
        totals[name] += 1
        counts.update((name, tag) for tag in matches(title, creator))
    inferred: dict[str, set[str]] = {}
    for (name, tag), n in counts.items():
        if n >= 3 and n >= 0.6 * totals[name]:
            inferred.setdefault(name, set()).add(tag)

    def tags(title: str, creator: str) -> set[str]:
        return matches(title, creator) | inferred.get(creator.strip().casefold(), set())

    for title, creator in db.execute("""
        SELECT title,creator FROM impressions JOIN candidates ON video=id
        WHERE batch>(SELECT max(batch)-3 FROM impressions)
    """):
        for tag in tags(title, creator):
            if limits[tag] == 1:
                limits[tag] = 0
    latest = db.execute("SELECT coalesce(max(batch),0) FROM impressions").fetchone()[0]
    for v in pool:
        v["last_page"] = latest
        v["pace"] = {tag: limits[tag] for tag in tags(v["title"], v["creator"])}
