"""Derive overlapping neighbours and broader subject groups from personal prototypes."""

import hashlib
from collections import defaultdict
from typing import Any


def average_groups(distance: Any, cut: float) -> Any:
    """Average-linkage cut for the bounded (at most 160) prototype matrix."""
    import numpy as np

    d = np.array(distance, dtype=np.float64, copy=True)
    np.fill_diagonal(d, np.inf)
    labels = np.arange(len(d))
    sizes = np.ones(len(d))
    for _ in range(len(d) - 1):
        a, b = divmod(int(d.argmin()), len(d))
        if d[a, b] >= cut:
            break
        merged = (d[a] * sizes[a] + d[b] * sizes[b]) / (sizes[a] + sizes[b])
        sizes[a] += sizes[b]
        labels[labels == b] = a
        d[a, :] = d[:, a] = merged
        d[b, :] = d[:, b] = np.inf
        d[a, a] = np.inf
    return labels


def decorate(topics: list[dict], neural: bool) -> list[dict]:
    import numpy as np

    if not topics:
        return topics
    matrix = np.asarray([t["center"] for t in topics], dtype=np.float32)
    affinity = matrix @ matrix.T
    # Zero vectors can occur when the fallback encoder has truncated the vocabulary.
    distance = np.clip(1.0 - affinity, 0, 2)
    memberships = average_groups(distance, 0.69 if neural else 0.86)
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
