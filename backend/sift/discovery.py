"""User-initiated network adapters. Never accept arbitrary URLs or send a profile."""

import json
import random
import re
import sqlite3
import time
from collections.abc import Callable
from hashlib import sha256
from itertools import zip_longest
from typing import Any

import httpx
from pydantic import BaseModel, Field

from .concepts import expand
from .takeout import ID, video_id

WIKI = "https://en.wikipedia.org/w/api.php"
DATA = "https://www.wikidata.org/w/api.php"
HN = "https://hn.algolia.com/api/v1/search_by_date"
OEMBED = "https://www.youtube.com/oembed"
HEADERS = {
    "User-Agent": "SiftDiscovery/0.4 (desktop; interactive public catalogue lookup)"
}
MAX_RUNS = 8


class Search(BaseModel):
    topic: str = Field(default="", max_length=64, pattern=r"^[\p{L}\p{M}\p{N} .,'-]*$")
    graph: bool = False


class Public:
    def __init__(self, client: httpx.Client, db: sqlite3.Connection):
        self.client = client
        self.db = db
        self.issues: set[str] = set()
        self.calls = 0
        self.hits = 0
        self.pending: list[tuple[str, str, int]] = []
        self.start = time.monotonic()
        self.disabled: set[str] = set()

    def read(self, url: str, /, **params: Any) -> dict:
        if url not in (WIKI, DATA, HN, OEMBED):
            raise ValueError("Unsupported provider")
        key = sha256(str(httpx.URL(url, params=params)).encode()).hexdigest()
        now = int(time.time())
        row = self.db.execute(
            "SELECT payload FROM public_cache WHERE key=? AND expires>?", (key, now)
        ).fetchone()
        if row:
            self.hits += 1
            return json.loads(row[0])
        if (
            url in self.disabled
            or self.calls >= 24
            or time.monotonic() - self.start > 24
        ):
            return {}
        self.calls += 1
        try:
            with self.client.stream(
                "GET",
                url,
                params=params,
                headers=HEADERS,
                timeout=4,
                follow_redirects=False,
            ) as response:
                if url == OEMBED and response.status_code in (400, 401, 404):
                    return {"unavailable": True}
                response.raise_for_status()
                data = bytearray()
                for chunk in response.iter_bytes():
                    data.extend(chunk)
                    if len(data) > 1_500_000:
                        raise ValueError("Oversized response")
                payload = json.loads(data)
                if not isinstance(payload, dict) or payload.get("error"):
                    raise ValueError("Unexpected response")
                self.pending.append(
                    (key, json.dumps(payload), now + (86400 if url == HN else 604800))
                )
                return payload
        except (httpx.HTTPError, ValueError, RecursionError):
            self.issues.add(
                {
                    WIKI: "Wikipedia",
                    DATA: "Wikidata",
                    HN: "HN index",
                    OEMBED: "YouTube metadata",
                }[url]
            )
            self.disabled.add(url)
            return {}

    def persist(self) -> None:
        self.db.execute("DELETE FROM public_cache WHERE expires<=unixepoch()")
        self.db.executemany(
            "INSERT OR REPLACE INTO public_cache VALUES(?,?,?)", self.pending
        )


def graph_terms(public: Public, topic: str) -> list[str]:
    """One Wikipedia hop plus Wikidata parent, part-of and related concepts."""
    args = dict(
        action="query",
        format="json",
        formatversion=2,
        prop="links|pageprops",
        plnamespace=0,
        pllimit=40,
        ppprop="wikibase_item",
        redirects=1,
    )
    if topic:
        args["titles"] = topic[:1].upper() + topic[1:]
    else:
        args.update(generator="random", grnnamespace=0, grnlimit=1)
    wiki = public.read(WIKI, **args)
    terms = []
    try:
        page = wiki["query"]["pages"][0]
        if not topic:
            terms.append(page["title"])
        terms.extend(
            link["title"] for link in page.get("links", []) if link.get("ns") == 0
        )
        entity = page.get("pageprops", {}).get("wikibase_item", "")
        if re.fullmatch(r"Q\d+", entity):
            claims = public.read(
                DATA, action="wbgetentities", format="json", ids=entity, props="claims"
            )["entities"][entity]["claims"]
            related = []
            for rel in ("P279", "P361", "P527", "P2579", "P1552", "P31"):
                for claim in claims.get(rel, [])[:3]:
                    value = claim.get("mainsnak", {}).get("datavalue", {}).get("value")
                    if isinstance(value, dict) and re.fullmatch(
                        r"Q\d+", str(value.get("id", ""))
                    ):
                        related.append(value["id"])
            if related:
                labels = public.read(
                    DATA,
                    action="wbgetentities",
                    format="json",
                    ids="|".join(dict.fromkeys(related)),
                    props="labels",
                    languages="en",
                )
                terms[:0] = [
                    obj["labels"]["en"]["value"]
                    for obj in labels.get("entities", {}).values()
                    if "en" in obj.get("labels", {})
                ]
    except (IndexError, AttributeError, TypeError, KeyError):
        public.issues.add("Knowledge graph")
    return list(
        dict.fromkeys(
            t
            for t in terms
            if isinstance(t, str)
            and re.fullmatch(r"[\w '-]{3,48}", t)
            and t.casefold() != topic.casefold()
        )
    )


def stories(
    public: Public, topic: str, seen: set[str], epoch: int | None = None
) -> list[tuple[str, str, str]]:
    params = dict(
        query=("youtube.com " + topic).strip(),
        tags="story",
        hitsPerPage=60,
        attributesToRetrieve="title,url,objectID",
        attributesToHighlight="",
        typoTolerance="false",
    )
    if epoch:
        params["numericFilters"] = f"created_at_i<{epoch}"
    result: dict[str, tuple[str, str, str]] = {}
    # Only request older pages when the current one cannot supply enough new IDs.
    for page in range(3):
        data = public.read(HN, **params, page=page)
        for entry in parse_stories(data.get("hits")):
            if entry[0] not in seen:
                result.setdefault(entry[0], entry)
        pages = data.get("nbPages")
        if len(result) >= 18 or type(pages) is not int or page + 1 >= pages:
            break
    return list(result.values())


def parse_stories(items: object) -> list[tuple[str, str, str]]:
    result: list[tuple[str, str, str]] = []
    if not isinstance(items, list):
        return result
    for item in items[:60]:
        if not isinstance(item, dict):
            continue
        url = item.get("url")
        if not isinstance(url, str) or "/shorts/" in url:
            continue
        try:
            vid = video_id(url)
        except ValueError:
            continue
        name = item.get("title")
        story = str(item.get("objectID", ""))
        if vid and isinstance(name, str) and story.isdecimal() and len(story) < 18:
            title = re.sub(r"\s*\[video\]\s*", " ", name, flags=re.I).strip()
            if 4 <= len(title) <= 512:
                result.append((vid, title, story))
    return result


def metadata(public: Public, vid: str) -> dict:
    if not re.fullmatch(ID, vid):
        return {}
    return public.read(
        OEMBED, url="https://www.youtube.com/watch?v=" + vid, format="json"
    )


def reserve(db: sqlite3.Connection) -> None:
    db.execute("BEGIN IMMEDIATE")
    db.execute("DELETE FROM usage WHERE day!=date('now')")
    updated = db.execute(
        """INSERT INTO usage VALUES(date('now'),1,unixepoch())
 ON CONFLICT(day) DO UPDATE SET attempts=attempts+1,last=unixepoch()
 WHERE attempts<? AND last<=unixepoch()-20""",
        (MAX_RUNS,),
    )
    if not updated.rowcount:
        db.rollback()
        raise ValueError(
            "Online limit reached. Wait 20 seconds between requests, up to 8 per UTC day."
        )
    db.commit()


def discover(
    db: sqlite3.Connection,
    request: Search,
    client: httpx.Client,
    progress: Callable[[str], None],
    rng: random.Random | None = None,
) -> dict:
    rng = rng or random.SystemRandom()
    public = Public(client, db)
    topic = " ".join(request.topic.split())
    progress("Looking for related subjects")
    terms = (graph_terms(public, topic) or expand(topic)) if request.graph else []
    progress("Checking public video links")
    seen = {
        row[0]
        for row in db.execute(
            "SELECT id FROM candidates UNION SELECT id FROM videos UNION SELECT video FROM actions WHERE active=1"
        )
    }
    pools = []
    queries = [topic] if topic else []
    if terms:
        queries.append(rng.choice(terms[:8]))
    for query in dict.fromkeys(queries):
        pools.append(stories(public, query, seen))
    # Sample a historical period independently of the local profile.
    epoch = int(time.time() // 86400 - rng.randint(1, 3650)) * 86400
    pools.append(stories(public, "", seen, epoch))
    if not any(pools):
        pools.append(stories(public, "", seen))
    for pool in pools:
        rng.shuffle(pool)
    found: list[tuple[str, str, str, str]] = []
    for group in zip_longest(*pools):
        for entry in group:
            if not entry or entry[0] in seen:
                continue
            vid, title, story = entry
            seen.add(vid)
            progress(f"Validating links · {len(found)} found")
            info = metadata(public, vid)
            creator = info.get("author_name")
            if isinstance(creator, str) and creator.strip() and len(creator) <= 160:
                found.append((vid, title, creator.strip(), story))
            if len(found) == 18 or OEMBED in public.disabled:
                break
        if len(found) == 18 or OEMBED in public.disabled:
            break
    public.persist()
    db.executemany(
        "INSERT OR IGNORE INTO candidates VALUES(?,?,?,'community',NULL,'')",
        [(v, t, c) for v, t, c, _ in found],
    )
    db.executemany(
        "INSERT OR IGNORE INTO origin(video,story) VALUES(?,?)",
        [(v, s) for v, _, _, s in found],
    )
    return dict(
        found=len(found),
        related=terms[:8],
        issues=sorted(public.issues),
        requests=public.calls,
        hits=public.hits,
    )
