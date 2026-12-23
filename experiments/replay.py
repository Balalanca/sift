"""Fixed synthetic chronological split. Candidate titles known at retrieval time."""

import numpy as np
from sift.model import cluster, encode
from sklearn.cluster import KMeans
from sklearn.preprocessing import normalize
from threadpoolctl import threadpool_limits


def run():
    train = [
        "ocean reef " + t
        for t in ["coral", "diving", "sharks", "currents", "shipwreck", "fish"]
    ] + [
        "ceramic clay wheel",
        "clay pottery glazing",
        "string quartet concert",
        "string quartet violin",
    ]
    pool = [
        "ceramic pottery",
        "quartet performance",
        "reef restoration",
        "coral diving",
        "guitar performance",
        "fishing",
        "clay geology",
        "ocean freight",
        "wheel alignment",
        "car restoration",
        "shark conservation",
        "concert lighting",
    ]
    relevant = {0, 1, 2, 3}

    def measure(name, scores):
        chosen = np.argsort(-scores, kind="stable")[:4]
        print(name, chosen.tolist(), "recall@4", len(set(chosen) & relevant) / 4)

    print("random expected recall@4", 4 / len(pool))
    for latent in (False, True):
        print("latent", latent)
        vectors, _, _ = encode(train + pool, latent)
        x, y = vectors[: len(train)], vectors[len(train) :]
        measure("single", y @ x.mean(axis=0))
        fixed = normalize(KMeans(3, n_init=10, random_state=42).fit(x).cluster_centers_)
        measure("kmeans", (y @ fixed.T).max(axis=1))
        _, centers = cluster(x, np.ones(len(x)))
        measure(f"dynamic k={len(centers)}", (y @ centers.T).max(axis=1))


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        run()
