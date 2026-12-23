import re
import sqlite3
import zipfile
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from typing import IO, Any, BinaryIO
from urllib.parse import parse_qs, urlsplit

import ijson

LIMIT = 512 * 1024**2
ID = r"[a-zA-Z0-9_-]{11}"


def video_id(url: str) -> str:
    u = urlsplit(url)
    if u.scheme not in ("http", "https"):
        return ""
    path = u.path.strip("/")
    if u.hostname == "youtu.be":
        value = path
    elif u.hostname in (
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "music.youtube.com",
    ):
        if path == "watch":
            value = parse_qs(u.query).get("v", [""])[0]
        elif path.startswith(("shorts/", "live/", "embed/")):
            value = path.split("/")[-1]
        else:
            return ""
    else:
        return ""
    return value if re.fullmatch(ID, value) else ""


def channel_id(item: Any) -> str:
    if isinstance(item, dict) and isinstance(item.get("subtitles"), list):
        for sub in item["subtitles"]:
            if isinstance(sub, dict):
                m = re.fullmatch(
                    r"https://(?:www[.])?youtube[.]com/channel/(UC[a-zA-Z0-9_-]{22})/?",
                    str(sub.get("url", "")),
                )
                if m:
                    return m[1]
    return ""


def normalize(item: Any) -> tuple[str, str, str, str] | None:
    if not isinstance(item, dict):
        return None
    try:
        vid = video_id(str(item.get("titleUrl") or item.get("url") or ""))
        if not vid:
            return None
        raw = str(item.get("time") or item.get("timestamp") or "").strip()
        if raw.isdigit() and len(raw) in (10, 13):
            dt = datetime.fromtimestamp(int(raw) / (1000 if len(raw) == 13 else 1), UTC)
        else:
            dt = datetime.fromisoformat(raw)
        if dt.tzinfo is None:
            return None
        stamp = dt.astimezone(UTC).isoformat()
    except (ValueError, OverflowError, OSError):
        return None
    title = item.get("title")
    title = (
        re.sub(
            r"^(Watched |Has visto |Vous avez regardé |Hai guardato |Assistiu a )",
            "",
            title.strip(),
            flags=re.I,
        )
        if isinstance(title, str)
        else ""
    )
    if title.startswith(("http://", "https://")) or title == vid:
        title = ""
    subs = item.get("subtitles")
    creator = (
        subs[0].get("name")
        if isinstance(subs, list) and subs and isinstance(subs[0], dict)
        else ""
    )
    return (
        vid,
        stamp,
        title[:512],
        creator.strip()[:160] if isinstance(creator, str) else "",
    )


def rows(stream: IO[bytes]) -> Iterator[Any]:
    header = stream.read(4096)
    offset = 3 if header.startswith(b"\xef\xbb\xbf") else 0
    if not header[offset:].lstrip().startswith(b"["):
        raise ValueError("Choose a JSON watch history array.")
    stream.seek(offset)
    yield from ijson.items(stream, "item")


def records(file: BinaryIO) -> Iterator[Any]:
    if file.seek(0, 2) > LIMIT:
        raise ValueError("File exceeds 512 MiB.")
    file.seek(0)
    if not zipfile.is_zipfile(file):
        file.seek(0)
        yield from rows(file)
        return
    with zipfile.ZipFile(file) as archive:
        members = [
            m
            for m in archive.infolist()
            if m.filename.lower().endswith(".json")
            and "youtube" in m.filename.lower()
            and re.search(
                r"watch[-_ ]history|verlauf der angesehenen videos|historial de reproducciones|historique des vidéos regardées|histórico de visualizações|cronologia visualizzazioni",
                m.filename.split("/")[-1],
                re.I,
            )
        ]
        if not members or sum(m.file_size for m in members) > LIMIT:
            raise ValueError(
                "Extract and select the individual watch history JSON (up to 512 MiB)."
            )
        for member in members:
            with archive.open(member) as inner:
                yield from rows(inner)


def ingest(
    db: sqlite3.Connection,
    file: BinaryIO,
    progress: Callable[[int], None] = lambda n: None,
) -> dict[str, int]:
    added = duplicates = skipped = 0
    for n, item in enumerate(records(file), 1):
        if n % 500 == 0:
            progress(n)
        row = normalize(item)
        if not row:
            skipped += 1
            continue
        vid, stamp, title, creator = row
        channel = channel_id(item)
        if channel:
            db.execute(
                "INSERT OR IGNORE INTO creator_links VALUES(?,?)", (vid, channel)
            )
        db.execute(
            """INSERT INTO videos VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET
  title=coalesce(nullif(excluded.title,''),title), creator=coalesce(nullif(excluded.creator,''),creator)
  WHERE (excluded.title!='' AND excluded.title IS NOT title)
     OR (excluded.creator!='' AND excluded.creator IS NOT creator)""",
            (vid, title, creator),
        )
        if db.execute(
            "INSERT OR IGNORE INTO events VALUES(?,?)", (vid, stamp)
        ).rowcount:
            added += 1
        else:
            duplicates += 1
    if not added + duplicates:
        raise ValueError("No timestamped YouTube watch links found.")
    db.execute(
        "INSERT INTO imports(added,duplicates,skipped) VALUES(?,?,?)",
        (added, duplicates, skipped),
    )
    return dict(added=added, duplicates=duplicates, skipped=skipped)
