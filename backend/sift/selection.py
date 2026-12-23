"""Constrained greedy selection with strict discovery quotas and a redundancy penalty."""

from collections import Counter
from typing import Any


def targets(intensity: int) -> dict[str, int]:
    novel = (15 * intensity + 50) // 100
    return {"new": novel, "match": 15 - novel}


def choose(
    pool: list[dict],
    vectors: Any,
    topics: list[dict],
    known: set[str],
    bias: dict[str, float],
    intensity: int,
    neural: bool,
    exposures: Counter,
    preferred: set[str] | None = None,
    excluded: set[str] | None = None,
) -> list[tuple[str, str]]:
    import numpy as np
    from threadpoolctl import threadpool_limits

    if not pool:
        return []
    with threadpool_limits(limits=1):
        similarities = (
            vectors @ np.asarray([t["center"] for t in topics], dtype=np.float32).T
            if topics
            else np.zeros((len(pool), 1))
        )
        raw = similarities.max(axis=1)
        # A coincidental match to one watch should not outrank a recurring interest.
        if topics:
            reliability = np.array(
                [
                    0.72
                    if t["state"] == "Provisional" or t.get("label") == "Other"
                    else 1.0
                    for t in topics
                ]
            )
            similarities *= reliability
        strongest = similarities.argmax(axis=1)
        best = similarities.max(axis=1)
        nearest = np.where(best >= (0.35 if neural else 0.12), strongest, -1)
        quotas = targets(intensity)
        groups = {name: i for i, name in enumerate(quotas)}
        creators = [v["creator"].strip().casefold() for v in pool]
        familiar = np.array([c in known for c in creators])
        gains = np.array([bias.get(v["id"], 0.0) for v in pool])
        exposure = np.array([min(4, exposures[c]) for c in creators])
        base = (
            best * (1 - 0.004 * intensity)
            + np.clip(gains, -0.4, 0.4)
            - 0.35 * familiar
            - 0.08 * exposure
        )
        if preferred:
            base -= 0.25 * np.array(
                [
                    bool(v.get("language")) and v["language"].lower() not in preferred
                    for v in pool
                ]
            )

        # The last slot holds neutral defaults for unmatched titles (nearest == -1).
        strengths = np.array([t.get("strength", 0) for t in topics] + [0])
        states = np.array([t["state"] for t in topics] + [""])[nearest]
        base += np.minimum(0.1, 0.04 * np.log1p(strengths))[nearest]
        base -= 0.1 * (states == "Temporary")
        connects = (
            np.count_nonzero(similarities >= (0.46 if neural else 0.28), axis=1) > 1
        )
        adjacent = connects | (best < (0.48 if neural else 0.28))
        threshold = 0.35 if neural else 0.12
        novel = (raw < threshold) & ~familiar & (exposure == 0) & (np.abs(gains) < 0.05)
        previous = np.array([v.get("last_batch") or 0 for v in pool])
        # Prefer unseen IDs, then rotate least recently shown matches.
        rotation_penalty = 10.0 * previous
        novel &= previous == 0
        if excluded:
            novel &= np.array([v["id"] not in excluded for v in pool])
        match = (nearest >= 0) & (states != "Provisional") & (gains > -0.15)
        category = np.where(novel, groups["new"], groups["match"])
        base += 0.07 * (states == "Emerging") - 0.10 * (states == "Dormant")
        base[novel] = -raw[novel]

        def explain(i: int) -> str:
            # Generate text only for the selected titles.
            index = nearest[i]
            if gains[i] > 0.1:
                reason = "Related to your feedback"
            elif index < 0:
                reason = "Explore a new subject" if topics else "Explore the catalogue"
            else:
                label = topics[index]["label"]
                if states[i] == "Dormant":
                    reason = "Revisit " + label
                elif connects[i]:
                    row = similarities[i].copy()
                    row[index] = -np.inf
                    reason = (
                        "Connects " + label + " and " + topics[row.argmax()]["label"]
                    )
                elif adjacent[i]:
                    reason = "Adjacent to " + label
                else:
                    reason = "Related to " + label
            return reason + (" • Familiar creator" if familiar[i] else " • New creator")

        quota = np.array(list(quotas.values()))
        creators_array = np.array(creators, dtype=object)
        parent_ids: dict[str, int] = {}
        parents = np.zeros(len(topics) + 1, dtype=int)
        for k, t in enumerate(topics):
            parent = t.get("parent")
            if parent:
                parents[k] = parent_ids.setdefault(parent, len(parent_ids) + 1)
        # nearest=-1 indexes the final empty slot for unseen topics.
        family = parents[nearest]
        counts = np.zeros(len(topics) + 1, dtype=int)
        families = np.zeros(len(parent_ids) + 1, dtype=int)
        categories = np.zeros(len(groups), dtype=int)
        redundancy = np.zeros(len(pool))
        eligible = novel | match
        chosen: list[tuple[str, str]] = []
        for _ in range(15):
            eligible &= (redundancy <= 0.94) & (categories[category] < quota[category])
            if not eligible.any():
                break
            scores = base - 0.34 * redundancy
            scores -= 0.15 * counts[nearest]
            scores -= 0.09 * families[family]
            # Interleave the two buckets. Never overfill one to mask a shortage.
            due = (len(chosen) + 1) * quotas["new"] / 15 - categories[groups["new"]]
            scores += 3 * (novel == (due >= 0.5))
            scores -= rotation_penalty
            scores[~eligible] = -np.inf
            j = int(scores.argmax())
            chosen.append((pool[j]["id"], explain(j)))
            categories[category[j]] += 1
            if nearest[j] >= 0:
                counts[nearest[j]] += 1
            if family[j]:
                families[family[j]] += 1
            eligible &= creators_array != creators[j]
            redundancy = np.maximum(redundancy, vectors @ vectors[j])
    return chosen
