"""Noncommercial research only. Never bundle the MovieLens files or user-level results."""

import csv
import hashlib
import io
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
from sift.db import database
from sift.encoder import cached
from sift.model import cluster
from threadpoolctl import threadpool_limits

FILE = Path("artifacts/ml-latest-small.zip")
HASH = "696d65a3dfceac7c45750ad32df2c259311949efec81f0f144fdfb91ebc9e436"
CUTOFF = 1420070400  # 2015-01-01 UTC


def read(name: str) -> list[dict]:
    with (
        zipfile.ZipFile(FILE) as z,
        z.open("ml-latest-small/" + name + ".csv") as stream,
    ):
        return list(csv.DictReader(io.TextIOWrapper(stream, encoding="utf-8-sig")))


def run(global_split: bool) -> None:
    if hashlib.sha256(FILE.read_bytes()).hexdigest() != HASH:
        raise ValueError("Unexpected dataset version")
    movies = {
        r["movieId"]: r["title"] + " " + r["genres"].replace("|", " ")
        for r in read("movies")
    }
    first: dict[str, int] = {}
    histories: dict[str, list] = defaultdict(list)
    for r in read("ratings"):
        stamp = int(r["timestamp"])
        movie = r["movieId"]
        first[movie] = min(first.get(movie, stamp), stamp)
        histories[r["userId"]].append((movie, float(r["rating"]), stamp))
    cases = []
    for history in histories.values():
        cutoff = (
            CUTOFF
            if global_split
            else sorted(e[2] for e in history)[int(len(history) * 0.75)]
        )
        train = [e for e in history if e[2] < cutoff and e[1] >= 4]
        seen = {m for m, _, stamp in history if stamp < cutoff}
        future = [
            e
            for e in history
            if e[2] >= cutoff and e[0] not in seen and (e[1] >= 4 or e[1] <= 2.5)
        ]
        test = [e for e in future if first[e[0]] < cutoff]
        if (
            len(train) >= 5
            and len(test) >= 5
            and any(e[1] >= 4 for e in test)
            and any(e[1] < 4 for e in test)
        ):
            cases.append(
                (
                    sorted(train, key=lambda e: -e[2]),
                    test,
                    sum(e[1] >= 4 for e in future),
                    cutoff,
                )
            )
    if not cases:
        raise ValueError("No mixed-label cases")
    keys = sorted({m for train, test, _, _ in cases for m, _, _ in train + test})
    print(
        "cases",
        len(cases),
        "titles",
        len(keys),
        "eligible future ratings",
        sum(len(c[1]) for c in cases),
        flush=True,
    )
    with database(Path("artifacts/movie-vectors.sqlite")) as db:
        matrix = cached(db, [movies[k] for k in keys])
        lookup = dict(zip(keys, matrix, strict=True))

    measures: dict[str, list] = defaultdict(list)
    coverage = []
    for train, test, total, cutoff in cases:
        x = np.stack([lookup[m] for m, _, _ in train])
        y = np.stack([lookup[m] for m, _, _ in test])
        age = np.array([(cutoff - s) / 86400 for _, _, s in train])
        truth = np.array([r >= 4 for _, r, _ in test])
        coverage.append(truth.sum() / total)
        weights = np.log1p(0.15 + 0.45 * 2 ** (-age / 365) + 0.4 * 2 ** (-age / 30))
        _, static = cluster(x, np.ones(len(x)), 0.48)
        _, decay = cluster(x, weights, 0.48)
        mean = y @ x.mean(axis=0)
        multi = (y @ decay.T).max(axis=1)
        scores = {
            "mean": mean,
            "static": (y @ static.T).max(axis=1),
            "temporal": multi,
            "blend": (mean + multi) / 2,
        }
        discount = 1 / np.log2(np.arange(2, 7))
        measures["random expectation"].append(
            [
                truth.mean(),
                5 / len(truth),
                truth.mean() * discount.sum() / discount[: truth.sum()].sum(),
            ]
        )
        for method, score in scores.items():
            hits = truth[np.argsort(-score, kind="stable")[:5]]
            measures[method].append(
                [
                    hits.mean(),
                    hits.sum() / truth.sum(),
                    (hits @ discount) / discount[: truth.sum()].sum(),
                ]
            )
    print("mean positive catalogue coverage", round(float(np.mean(coverage)), 4))
    for method, values in measures.items():
        print(method, "P@5 Recall@5 NDCG@5", np.mean(values, axis=0).round(4))

    rng = np.random.default_rng(42)
    samples = rng.integers(len(cases), size=(5000, len(cases)))
    for method in ("static", "temporal", "blend"):
        delta = np.asarray(measures[method])[:, 2] - np.asarray(measures["mean"])[:, 2]
        print(
            method,
            "paired NDCG lift vs mean, 95% bootstrap interval",
            round(float(delta.mean()), 5),
            np.quantile(delta[samples].mean(axis=1), [0.025, 0.975]).round(5),
        )


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        for split in (True, False):
            run(split)
