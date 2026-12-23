"""Time the constrained selector on reproducible synthetic inputs without inference."""

from collections import Counter
from statistics import median
from time import perf_counter

import numpy as np
from sift.selection import choose
from threadpoolctl import threadpool_limits


def run(n, seed=217):
    rng = np.random.default_rng(seed)
    centers = rng.standard_normal((48, 384), dtype=np.float32)
    centers /= np.linalg.norm(centers, axis=1, keepdims=True)
    vectors = rng.standard_normal((n, 384), dtype=np.float32)
    vectors += centers[np.arange(n) % 48] * rng.uniform(0, 24, (n, 1))
    vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
    topics = [
        {
            "label": str(i),
            "center": c,
            "parent": str(i % 10),
            "state": "Dormant" if i % 7 == 0 else "Established",
        }
        for i, c in enumerate(centers)
    ]
    pool = [{"id": str(i), "creator": str(i // 3)} for i in range(n)]
    times = []
    with threadpool_limits(limits=1):
        for _ in range(6):
            start = perf_counter()
            result = choose(pool, vectors, topics, {"1", "7"}, {}, 70, True, Counter())
            times.append((perf_counter() - start) * 1000)
    print(n, round(median(times[1:]), 2), "ms", [int(i) for i, _ in result])


if __name__ == "__main__":
    for size in (150, 5000):
        run(size)
