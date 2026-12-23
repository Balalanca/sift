"""Generate and time private-data-free Takeout imports in isolated storage."""

import json
import os
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter, process_time

from multilingual import GROUPS
from sift.db import database
from sift.model import public_profile, rebuild
from sift.ranking import refresh, seed
from sift.takeout import ingest


def run(root: Path) -> None:
    file = root / "synthetic.json"
    date = datetime(2026, 1, 1, tzinfo=UTC)
    with file.open("w", encoding="utf-8") as f:
        f.write("[")
        for i in range(50000):
            vid = i % 12500
            title = GROUPS[vid % 12][vid // 12 % 5]
            entry = {
                "title": f"Watched {title} episode {vid}",
                "time": (date - timedelta(hours=i)).isoformat(),
                "titleUrl": f"https://youtu.be/S{vid:010d}",
                "subtitles": [{"name": f"Studio {vid % 750}"}],
            }
            if i:
                f.write(",")
            json.dump(entry, f)
        f.write("]")
    profile = root / "bench.sqlite3"
    for attempt in range(2):
        with database(profile) as db, file.open("rb") as stream:
            seed(db)
            start = perf_counter()
            print(
                "pass",
                attempt,
                ingest(db, stream),
                round(perf_counter() - start, 3),
                flush=True,
            )
            start = perf_counter()
            stages = {}

            def mark(stage, stages=stages):
                stages.setdefault(stage.split(" ")[0], perf_counter())

            cpu = process_time()
            model = rebuild(db, mark)
            print("model CPU seconds", round(process_time() - cpu, 3))
            if "Clustering" in stages:
                print(
                    "cluster and persist s",
                    round(perf_counter() - stages["Clustering"], 3),
                )
            print(
                "cached vectors",
                db.execute("SELECT COUNT(*) FROM embeddings").fetchone()[0],
            )
            print(
                model["version"],
                model["sample"],
                len(model["interests"]),
                "model s",
                round(perf_counter() - start, 3),
                flush=True,
            )
            if not attempt:
                start = perf_counter()
                print("picks", refresh(db), "rank s", round(perf_counter() - start, 3))
            times = []
            for _ in range(30):
                start = perf_counter()
                public_profile(db)
                times.append(perf_counter() - start)
            print("summary ms", round(1000 * median(times), 3))
        print("db bytes", profile.stat().st_size)
        if os.name == "nt":
            subprocess.run(
                [
                    "powershell.exe",
                    "-NoProfile",
                    "-Command",
                    f"Get-Process -Id {os.getpid()} | Select-Object WorkingSet64,PeakWorkingSet64,PrivateMemorySize64",
                ],
                check=True,
            )


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        run(Path(folder))
