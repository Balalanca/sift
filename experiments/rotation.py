"""Synthetic inventory stress. No profile, network or browser access."""

import time
from collections import Counter

import numpy as np
from sift.selection import choose, targets


def main():
    timings = []
    for intensity in range(101):
        known = {str(i) for i in range(600)} if intensity <= 50 else set()
        scores = {str(i): (1.0, "Repeated interest · Chess") for i in range(300)}
        pool = [
            {"id": str(i), "creator": str(i), "title": f"Story {i}"} for i in range(600)
        ]
        exposures = Counter()
        seen = set()
        for _ in range(20):
            # Synthetic orthogonal title vectors isolate quota and rotation logic.
            start = time.perf_counter()
            vectors = np.eye(len(pool), dtype=np.float32)
            page = choose(
                pool, vectors, [], known, {}, intensity, True, exposures, home=scores
            )
            timings.append(time.perf_counter() - start)
            assert len(page) == 15
            assert sum(k not in scores for k, _ in page) == targets(intensity)["new"]
            assert not seen.intersection(k for k, _ in page)
            seen.update(k for k, _ in page)
            exposures.update(k for k, _ in page)
            pool = [v for v in pool if v["id"] not in seen]
    print(
        f"{len(timings)} pages passed. Selection p95 {np.percentile(timings, 95) * 1000:.1f} ms."
    )


if __name__ == "__main__":
    main()
