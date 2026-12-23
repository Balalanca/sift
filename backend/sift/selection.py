"""Constrained greedy selection with soft discovery quotas and a redundancy penalty."""

from collections import Counter
from typing import Any


def targets(intensity: int) -> dict[str, int]:
    novel = 1 + round(2 * (intensity / 70) ** 2)
    adjacent = 2 + round(intensity / 35)
    return {
        "new": novel,
        "adjacent": adjacent,
        "match": 13 - novel - adjacent,
        "dormant": 1,
        "familiar": 1,
    }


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
        strongest = similarities.argmax(axis=1)
        best = similarities.max(axis=1)
        nearest = np.where(best >= (0.35 if neural else 0.12), strongest, -1)
        buckets = []
        reasons = []
        creators = [v["creator"].strip().casefold() for v in pool]
        base = np.zeros(len(pool))
        for i, item in enumerate(pool):
            topic = nearest[i]
            familiar = creators[i] in known
            gain = bias.get(item["id"], 0.0)
            if topic < 0:
                bucket = "new"
                reason = "Explore a new subject" if topics else "Explore the catalogue"
            else:
                t = topics[topic]
                related = np.flatnonzero(similarities[i] >= (0.46 if neural else 0.28))
                if t["state"] == "Dormant":
                    bucket = "dormant"
                    reason = "Revisit " + t["label"]
                elif len(related) > 1:
                    other = max(
                        (j for j in related if j != topic),
                        key=lambda j: similarities[i, j],
                    )
                    bucket = "adjacent"
                    reason = "Connects " + t["label"] + " and " + topics[other]["label"]
                elif best[i] < (0.48 if neural else 0.28):
                    bucket = "adjacent"
                    reason = "Adjacent to " + t["label"]
                else:
                    bucket = "match"
                    reason = "Related to " + t["label"]
            if gain > 0.1:
                reason = "Related to your feedback"
            reasons.append(
                reason + (" • Familiar creator" if familiar else " • New creator")
            )
            buckets.append("familiar" if familiar else bucket)
            base[i] = (
                best[i] * (1 - 0.004 * intensity)
                + np.clip(gain, -0.4, 0.4)
                - 0.35 * familiar
                - 0.08 * min(4, exposures[creators[i]])
            )
            if (
                preferred
                and item.get("language")
                and item["language"].lower() not in preferred
            ):
                base[i] -= 0.25
            if topic >= 0:
                # Flatten interest strength, cap the effect of short-lived bursts.
                base[i] += min(0.1, 0.04 * np.log1p(topics[topic].get("strength", 0)))
                if topics[topic]["state"] == "Temporary":
                    base[i] -= 0.1
        quotas = targets(intensity)
        counts: Counter = Counter()
        categories: Counter = Counter()
        families: Counter = Counter()
        redundancy = np.zeros(len(pool))
        eligible = np.ones(len(pool), dtype=bool)
        chosen = []
        used = set()
        for _ in range(15):
            scores = base - 0.34 * redundancy
            for i in np.flatnonzero(eligible).tolist():
                group = buckets[i]
                topic = nearest[i]
                if (
                    creators[i] in used
                    or (group == "familiar" and categories[group] >= 1)
                    or (topic >= 0 and counts[topic] >= 3)
                    or redundancy[i] > 0.94
                ):
                    eligible[i] = False
                    continue
                if topic >= 0:
                    scores[i] -= 0.15 * counts[topic]
                    parent = topics[topic].get("parent")
                    if parent:
                        scores[i] -= 0.09 * families[parent]
                if categories[group] < quotas[group]:
                    scores[i] += 1.2
            if not eligible.any():
                break
            j = int(np.where(eligible, scores, -np.inf).argmax())
            chosen.append((pool[j]["id"], reasons[j]))
            categories[buckets[j]] += 1
            counts[nearest[j]] += 1
            if nearest[j] >= 0:
                families[topics[nearest[j]].get("parent")] += 1
            used.add(creators[j])
            eligible[j] = False
            redundancy = np.maximum(redundancy, vectors @ vectors[j])
    return chosen
