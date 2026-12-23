"""Derive overlapping neighbours and broader subject groups from personal prototypes."""

import hashlib
from collections import defaultdict
from typing import Any


def decorate(topics: list[dict], neural: bool) -> list[dict]:
    import numpy as np
    from sklearn.cluster import AgglomerativeClustering

    if not topics:
        return topics
    matrix = np.asarray([t["center"] for t in topics], dtype=np.float32)
    affinity = matrix @ matrix.T
    # Zero vectors can occur when the fallback encoder has truncated the vocabulary.
    distance = np.clip(1.0 - affinity, 0, 2)
    np.fill_diagonal(distance, 0)
    memberships = (
        AgglomerativeClustering(
            metric="precomputed",
            linkage="average",
            n_clusters=None,
            distance_threshold=0.69 if neural else 0.86,
        ).fit_predict(distance)
        if len(topics) > 1
        else [0]
    )
    groups: dict[int, list[int]] = {}
    for i, group in enumerate(memberships):
        groups.setdefault(int(group), []).append(i)
    for indices in groups.values():
        scores: dict[str, float] = defaultdict(float)
        for i in indices:
            for label in topics[i]["label"].split(" · "):
                scores[label] += float(topics[i]["strength"])
        parent = " / ".join(sorted(scores, key=lambda key: -scores[key])[:2])
        for i in indices:
            t = topics[i]
            t["parent"] = parent if len(indices) > 1 else ""
            t["community"] = int(hashlib.sha256(parent.encode()).hexdigest()[:6], 16)
            t["links"] = [
                int(j)
                for j in np.argsort(-affinity[i])
                if j != i and affinity[i, j] > (0.34 if neural else 0.12)
            ][:4]
            t["familySize"] = len(indices)
    return topics


def label_terms(features: Any, terms: Any, mask: Any, global_counts: Any) -> str:
    import numpy as np
    from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

    sums = np.asarray(features[mask].sum(axis=0)).ravel()
    # Distinctive terms, downweighting shared series prefixes and common filler words.
    scores = sums / np.sqrt(1 + global_counts)
    order = np.argsort(-scores, kind="stable")
    words = [
        terms[i]
        for i in order[:40]
        if scores[i] > 0
        and 2 <= len(terms[i]) <= 24
        and terms[i].isalpha()
        and terms[i] not in ENGLISH_STOP_WORDS
        and terms[i]
        not in {
            "official",
            "video",
            "youtube",
            "shorts",
            "www",
            "https",
            "com",
            "feat",
            "lyrics",
            "full",
            "live",
            "music",
            "new",
            "watch",
            "episode",
            "avec",
            "din",
            "mai",
            "pentru",
            "este",
            "care",
            "the",
            "and",
            "und",
            "der",
            "die",
            "das",
            "des",
            "les",
            "que",
            "una",
            "del",
            "por",
            "las",
            "los",
        }
    ]
    return " · ".join(words[:2]) or "Other"
