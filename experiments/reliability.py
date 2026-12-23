"""Operator-run local replay. No browsing, network, identifiers or title logs."""

import argparse
import hashlib
import json
import os
import sqlite3
import sys
import time
from collections import Counter
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from sift import ranking
from sift.home import EvidenceCache
from sift.selection import targets

SETTINGS = (0, 5, 10, 20, 25, 35, 50, 51, 75, 100)
SLIDER = (*SETTINGS, 50, 25, 0)


def full_sample(batches):
    # Coverage measures attempts, independently of the quality of the pages.
    return all(
        [row.get("mix") for row in batches.get(str(mix), [])] == [mix] * 20
        for mix in SETTINGS
    ) and [row.get("mix") for row in batches.get("slider", [])] == list(SLIDER)


def timing(rows):
    # This first sample can include model initialization. It is not necessarily
    # a cold start when another sequence has already loaded the model.
    subsequent = [r["ms"] for r in rows[1:]]
    return (rows[0]["ms"], round(np.percentile(subsequent, 95)) if subsequent else None)


def opening_stats(picks, counts):
    # Store aggregate concentration only. Do not retain creator or subject
    # names, even as hashes, in the local daily reports.
    first = picks[:5]
    counts.update(v["creator"].strip().casefold() for v in first)
    tags = [
        v["reason"].split(" • ")[0].casefold()
        for v in first
        if v["reason"].startswith("Repeated interest · ")
        and not v["reason"].startswith("Repeated interest · Familiar series")
    ]
    return {
        "distinct_leads": len(counts),
        "most_leads": max(counts.values(), default=0),
        "repeated_interests": len(tags) - len(set(tags)),
    }


def measure(db, setting, pages):
    db.execute("SAVEPOINT replay")
    prefs = ranking.settings(db)
    prefs.audio_check = True
    steps = SLIDER if setting == "slider" else [setting] * pages
    seen = set()
    titles = set()
    leads = Counter()
    rows = []
    memo = EvidenceCache()
    for mix in steps:
        prefs.exploration = mix
        db.execute(
            "INSERT OR REPLACE INTO preferences VALUES(1,?)", (prefs.model_dump_json(),)
        )
        start = time.perf_counter()
        count = ranking.refresh(db, rotate=True, offline=True, memo=memo)
        picks = ranking.available(db, True) if count else []
        ids = {v["id"] for v in picks}
        names = {" ".join(v["title"].lower().split()) for v in picks}
        novel = sum(v["reason"].startswith("Explore") for v in picks)
        double = sum(
            v["reason"].startswith("Explore") and "New creator" in v["reason"]
            for v in picks
        )
        rows.append(
            {
                **opening_stats(picks, leads),
                "mix": mix,
                "size": len(picks),
                "repeated": len(seen & ids),
                "same_title": len(titles & names),
                "returning": sum(v["returning_pick"] for v in picks),
                "new_creator": sum("New creator" in v["reason"] for v in picks),
                "novel": novel,
                "double": double,
                "wrong_mix": len(picks) == 15 and novel != targets(mix)["new"],
                "ms": round((time.perf_counter() - start) * 1000),
            }
        )
        seen.update(ids)
        titles.update(names)
        if not count and setting != "slider":
            break
    db.execute("ROLLBACK TO replay")
    db.execute("RELEASE replay")
    print(
        setting,
        "full",
        sum(r["size"] == 15 for r in rows),
        "unique",
        len(seen),
        "repeat",
        sum(r["repeated"] for r in rows),
        "returning",
        sum(r["returning"] for r in rows),
        "top-five creators / max appearances / repeated tags",
        rows[-1]["distinct_leads"],
        rows[-1]["most_leads"],
        sum(r["repeated_interests"] for r in rows),
        "new creators/page",
        round(np.mean([r["new_creator"] for r in rows]), 1),
        "mix errors",
        sum(r["wrong_mix"] or (r["mix"] <= 50 and r["double"] > 0) for r in rows),
        "first / subsequent p95 ms",
        *timing(rows),
        flush=True,
    )
    return rows


def summary(folder):
    # Repeated runs on one date are measurements, not extra days of uptime.
    dates = set()
    complete = set()
    for path in sorted(folder.glob("????????T??????Z.json")):
        try:
            run = json.loads(path.read_text(encoding="utf-8"))
            stamp = datetime.fromisoformat(run["start"])
            batches = run["pages"]
            if run.get("error"):
                print(stamp.isoformat(), "incomplete")
                continue
            print(
                stamp.isoformat(),
                "installed",
                run["installed"],
                "source",
                run["source"][:10],
                "checks",
                run["integrity"] and run["package_matches"],
            )
            for mix, rows in batches.items():
                print(
                    mix,
                    "full",
                    sum(r["size"] == 15 for r in rows),
                    "repeat",
                    sum(r["repeated"] for r in rows),
                    "duplicate titles",
                    sum(r["same_title"] for r in rows),
                    "top-five creators / max appearances / repeated tags",
                    rows[-1].get("distinct_leads", "-"),
                    rows[-1].get("most_leads", "-"),
                    sum(r.get("repeated_interests", 0) for r in rows)
                    if "repeated_interests" in rows[-1]
                    else "-",
                    "previous",
                    sum(r["returning"] for r in rows),
                    "errors",
                    sum(
                        r["wrong_mix"]
                        or (int(r.get("mix", mix)) <= 50 and r["double"] > 0)
                        for r in rows
                    ),
                    "first / subsequent p95 ms",
                    *timing(rows),
                )
            full = full_sample(batches)
            dates.add(stamp.date())
            if full:
                complete.add(stamp.date())
        except (ValueError, KeyError, TypeError, OSError, IndexError, AttributeError):
            print("Incomplete local report")
    print("Distinct UTC dates sampled", len(dates))
    print("UTC dates with all 213 attempts", len(complete))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--daily", action="store_true")
    parser.add_argument("--slider-only", action="store_true")
    parser.add_argument("--summary", action="store_true")
    parser.add_argument("--pages", type=int, choices=range(1, 21), default=20)
    parser.add_argument(
        "--mix",
        type=int,
        nargs="+",
        choices=range(101),
        default=SETTINGS,
    )
    args = parser.parse_args()
    base = Path(os.environ["LOCALAPPDATA"])
    folder = base / "SiftReliability"
    if args.summary:
        summary(folder)
        return
    profile = base / "Sift/profile.sqlite3"
    installed = base / "Programs/Sift/extension"
    manifest = json.loads((installed / "manifest.json").read_text(encoding="utf-8"))
    bundle = ROOT / (
        "artifacts/v" + manifest["version"].replace(".", "") + "/dist/Sift"
    )

    def matches(relative):
        a, b = bundle / relative, installed.parent / relative
        if not a.is_file() or not b.is_file():
            return False
        with a.open("rb") as f, b.open("rb") as g:
            return (
                hashlib.file_digest(f, "sha256").digest()
                == hashlib.file_digest(g, "sha256").digest()
            )

    stamp = datetime.now(UTC)
    report = {
        "start": stamp.isoformat(),
        "installed": manifest["version"],
        "package_matches": matches("Sift.exe")
        and all(
            matches(p.relative_to(bundle))
            for p in (bundle / "extension").glob("*")
            if p.is_file()
        ),
        "source": hashlib.sha256(
            b"".join(
                p.read_bytes() for p in sorted((ROOT / "backend/sift").glob("*.py"))
            )
        ).hexdigest(),
        "pages": {},
    }
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA temp_store=MEMORY")
        with closing(sqlite3.connect(profile.as_uri() + "?mode=ro", uri=True)) as src:
            src.backup(db)
        report["integrity"] = db.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        print(
            "Integrity",
            report["integrity"],
            "Package",
            report["package_matches"],
            flush=True,
        )
        try:
            if not args.slider_only:
                for mix in args.mix:
                    report["pages"][mix] = measure(db, mix, args.pages)
            if args.daily or args.slider_only:
                report["pages"]["slider"] = measure(db, "slider", len(SLIDER))
        except Exception as exc:
            report["error"] = type(exc).__name__
            raise
        finally:
            if args.daily:
                folder.mkdir(exist_ok=True)
                report["end"] = datetime.now(UTC).isoformat()
                with (folder / (stamp.strftime("%Y%m%dT%H%M%SZ") + ".json")).open(
                    "x"
                ) as f:
                    json.dump(report, f)


if __name__ == "__main__":
    main()
