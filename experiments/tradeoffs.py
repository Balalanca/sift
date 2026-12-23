"""Offline selection and adaptive allocation diagnostics. No user labels or network."""

from collections import Counter

import numpy as np
from multilingual import GROUPS
from sift.encoder import embed
from sift.selection import choose
from threadpoolctl import threadpool_limits


def ranking() -> None:
    rng = np.random.default_rng(42)
    vectors = embed([t for g in GROUPS for t in g]).reshape(12, 5, 384)
    reports = {key: [] for key in ("nearest", "0", "70", "100")}
    for _ in range(60):
        ids = rng.choice(12, 5, replace=False)
        centers = vectors[ids, :2].mean(axis=1)
        centers /= np.linalg.norm(centers, axis=1, keepdims=True)
        profile = [
            {
                "label": str(j),
                "center": c,
                "state": "Dormant" if j == 4 else "Established",
            }
            for j, c in enumerate(centers)
        ]
        # Hold out three items per group. One known and two unfamiliar creator slots per group.
        groups = np.repeat(np.arange(12), 3)
        creators = [
            f"studio-{i // 3}" if i % 3 == 0 else f"guest-{i}" for i in range(36)
        ]
        known = {f"studio-{j}" for j in ids}
        pool = [{"id": str(i), "creator": name} for i, name in enumerate(creators)]
        x = vectors[:, 2:].reshape(36, 384)
        relevance = (x @ centers.T).max(axis=1)
        for key, rows in reports.items():
            if key == "nearest":
                selected = np.argsort(-relevance)[:15].tolist()
            else:
                selected = [
                    int(i)
                    for i, _ in choose(
                        pool, x, profile, known, {}, int(key), True, Counter()
                    )
                ]
            n = len(selected)
            if n < 2:
                raise ValueError("Unexpected empty batch")
            subjects = groups[selected]
            sim = x[selected] @ x[selected].T
            unfamiliar = np.mean([creators[j] not in known for j in selected])
            rows.append(
                [
                    n,
                    np.isin(subjects, ids).mean(),
                    len(set(subjects)),
                    unfamiliar,
                    1 - sim[np.triu_indices(n, 1)].mean(),
                    ids[-1] in subjects,
                ]
            )
    for key, rows in reports.items():
        print(
            key,
            "size, familiar-topic share, distinct topics, unfamiliar creator share, diversity, dormant hit",
            np.mean(rows, axis=0).round(3),
        )


def bandit() -> None:
    # Only explicit synthetic ratings are observed. Ten percent uniform exploration stays active.
    for scenario in ("stable", "switch"):
        for policy in ("uniform", "posterior", "discounted"):
            scores = []
            for trial in range(100):
                rng = np.random.default_rng(trial)
                success = np.ones(4)
                failure = np.ones(4)
                rewards = []
                for step in range(200):
                    rates = [0.62, 0.45, 0.28, 0.18]
                    if scenario == "switch" and step >= 100:
                        rates.reverse()
                    if policy == "uniform" or rng.random() < 0.1:
                        arm = int(rng.integers(4))
                    else:
                        arm = int(np.argmax(rng.beta(success, failure)))
                    reward = int(rng.random() < rates[arm])
                    if policy == "discounted":
                        success = 1 + 0.97 * (success - 1)
                        failure = 1 + 0.97 * (failure - 1)
                    success[arm] += reward
                    failure[arm] += 1 - reward
                    rewards.append(reward)
                scores.append([np.mean(rewards[:100]), np.mean(rewards[100:])])
            print(
                scenario,
                policy,
                "first / last 100 synthetic positive rate",
                np.mean(scores, axis=0).round(3),
            )


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        ranking()
        bandit()
