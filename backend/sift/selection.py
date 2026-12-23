"""Constrained greedy selection with strict discovery quotas and a redundancy penalty."""

import re
from collections import Counter
from typing import Any

from .gateway import AudioGate
from .home import announcement, subject_root

PROMOTION = re.compile(
    r"\b(?:subscribe (?:now )?to win|claim your free (?:gift|prize)|you won['’]t believe (?:what|who|how)|what happens next will (?:shock|surprise) you)\b",
    re.I,
)
LISTING = re.compile(
    r"\b(?:house|apartment|condo|property|villa|townhouse|flat|land) for (?:sale|rent)\b",
    re.I,
)
CONTINUATION = re.compile(
    r"\b(?:part|episode|ep|pt)\.?\s*#?0*(?:[2-9]|[1-9]\d+)\b", re.I
)


PREVIEW = re.compile(
    r"\b(?:test stream|stream test|starting soon|teaser|preview|trailer|live stream replay)\b",
    re.I,
)
FRAGMENT = re.compile(
    r"\b(?:lecture|session|lesson|chapter|unit|class|week|lesson plan)\s*#?\d+\b|\.(?:m4v|mov|wmv|mp4)\b|\b(?:screencast|practice exam|answer key|homework)\b",
    re.I,
)
STORY = re.compile(
    r"\b(?:the story of|what happened to|the rise (?:and fall )?of|behind the scenes|inside the|documentary|a history of|the origins? of|the science of|the mystery of|i (?:built|spent|tried|made|visited|tested|survived))\b|^(?:why |how (?:i|we|a|the|one|did|does) |what if )",
    re.I,
)


def introduction(title: str) -> float:
    """A soft prior for a standalone story over a clip from an ongoing course."""
    if FRAGMENT.search(title):
        return -0.5
    if len(title.split()) < 4:
        return -0.12
    return 0.21 if STORY.search(title) else 0.0


def subject_groups(
    pool: list[dict],
    creators: list[str],
    home: dict[str, tuple[float, str]],
    indices: list[int],
) -> dict[int, str]:
    """Group related cards for spacing only. Never confer eligibility."""
    explicit: dict[int, str] = {}
    evidence: dict[str, Counter[str]] = {}
    for i in indices:
        reason = home.get(pool[i]["id"], (0.0, ""))[1]
        if reason.startswith("Repeated interest · ") and not reason.endswith(
            "· Familiar series"
        ):
            tag = reason.removeprefix("Repeated interest · ").casefold()
            explicit[i] = tag
            evidence.setdefault(creators[i], Counter())[tag] += 1
    # Channel-only matches may omit the subject (e.g. just a match score).
    # Group them with a consistent subject, never with a generic reason.
    consistent = {}
    for creator, votes in evidence.items():
        key, n = votes.most_common(1)[0]
        if n >= 2 and n >= 0.7 * votes.total():
            consistent[creator] = key
    for i in indices:
        if i not in explicit:
            root = subject_root(pool[i].get("title", ""))
            group = (
                root or pool[i].get("channel_subject") or consistent.get(creators[i])
            )
            if group:
                explicit[i] = group
    return explicit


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
    older: set[str] | None = None,
    home: dict[str, tuple[float, str]] | None = None,
    gate: AudioGate | None = None,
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
        topic_score = raw
        if neural and len(topics) >= 16:
            # Generic title phrasing can match many centres weakly. Discount
            # only the shared component, retaining a hard ceiling on raw similarity.
            background = np.clip(similarities.mean(axis=1), 0, 0.10)
            topic_score = raw - background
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
        threshold = 0.35 if neural else 0.12
        nearest = np.where(
            (best >= threshold) & (topic_score >= threshold), strongest, -1
        )
        quotas = targets(intensity)
        groups = {name: i for i, name in enumerate(quotas)}
        creators = [v["creator"].strip().casefold() for v in pool]
        familiar = np.array(
            [
                v.get("recent_channel", c in known)
                for c, v in zip(creators, pool, strict=True)
            ]
        )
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
        novel = (
            (topic_score < threshold)
            & ~familiar
            & (exposure == 0)
            & (np.abs(gains) < 0.05)
        )
        guided = 0 < intensity <= 50
        if guided:
            novel = (
                familiar
                & (topic_score < (0.50 if neural else 0.12))
                & (np.abs(gains) < 0.05)
            )
        previous = np.array([v.get("last_batch") or 0 for v in pool])
        # Prefer unseen IDs, then rotate least recently shown matches.
        rotation_penalty = 10.0 * previous
        novel &= previous == 0
        if excluded:
            novel &= np.array([v["id"] not in excluded for v in pool])
        match = (nearest >= 0) & (states != "Provisional") & (gains > -0.15)
        if home is not None:
            if guided and intensity < 25:
                home = dict(home)
                for i, v in enumerate(pool):
                    if not novel[i] and v.get("channel_fallback"):
                        home[v["id"]] = v["channel_fallback"]
            grounded = np.array([v["id"] in home for v in pool])
            novel &= ~grounded
            match = grounded & (gains > -0.15)
        nearest[novel] = -1
        # Avoid spending a language check on a classified ad.
        for idx in np.flatnonzero(novel):
            if LISTING.search(pool[idx].get("title", "")):
                novel[idx] = False
        if gate is not None:
            allowed = gate.eligible([pool[i] for i in np.flatnonzero(novel)])
            novel &= np.array([v["id"] in allowed for v in pool])
        category = np.where(novel, groups["new"], groups["match"])
        base += 0.07 * (states == "Emerging") - 0.10 * (states == "Dormant")
        if home is not None:
            home_scores = np.array([home.get(v["id"], (0.0, ""))[0] for v in pool])
            base[match] = (
                home_scores + 0.22 * best + np.clip(gains, -0.2, 0.25) - 0.09 * exposure
            )[match]
        reserve_bonus = np.zeros(len(pool))
        if home is not None and intensity == 0 and exposures:
            # When fewer than two pages of channels remain, preserve some
            # one-off matches for later. Never broaden Home to fill a page.
            fresh = np.flatnonzero(match & (previous == 0)).tolist()
            remaining = Counter(creators[i] for i in fresh)
            if len(remaining) < 2 * quotas["match"] or sum(
                remaining.values()
            ) >= 4 * len(remaining):
                for i in fresh:
                    reserve_bonus[i] += 0.13 * min(9, remaining[creators[i]] - 1)
            # Preserve singletons when the catalogue is concentrated.
            # A channel can fill at most one position per page.
            depth = Counter(creators[i] for i in np.flatnonzero(match))
            if sum(depth.values()) > 4 * len(depth):
                for i in fresh:
                    reserve_bonus[i] += 0.04 * min(20, depth[creators[i]] - 1)
        # At maximum exploration the pool is already shuffled. Give equal
        # chances to all eligible subjects instead of favoring outliers.
        base[novel] = 0
        if 50 < intensity < 100:
            # Just above halfway, prefer a bridge to the viewer's interests.
            # The strict exclusion checks have already removed familiar topics.
            # Progress outward before switching to uniform sampling at 100.
            target = 0.40 - 0.004 * (intensity - 51)
            base[novel] = -3.2 * np.abs(raw[novel] - target)
            for i in np.flatnonzero(novel).tolist():
                base[i] += introduction(pool[i].get("title", ""))
        if home is not None and intensity <= 50:
            affinity = np.array([v.get("affinity", 0.0) for v in pool])
            base[match] += 0.20 * affinity[match] * (exposure[match] > 0)
            if guided:
                # A new subject needs a credible channel anchor. Prefer a
                # modest step away from the profile to the most distant title.
                base[novel] = (
                    (0.90 - intensity * 0.012) * affinity[novel]
                    - 1.45 * np.abs(raw[novel] - (0.425 - 0.0065 * intensity))
                    - 0.055 * exposure[novel]
                    - np.array(
                        [
                            (0.009 * intensity - 0.18)
                            if pool[i].get("adjacent_angle")
                            else 0.0
                            for i in np.flatnonzero(novel)
                        ]
                    )
                )
            # For less familiar channels, a broad subject match alone can
            # describe a very different activity. Prefer stronger examples.
            if intensity > 0:
                base[match & ~familiar] -= 0.35 * np.clip(
                    (1.05 - home_scores[match & ~familiar]) / 0.25, 0, 1
                )
            # Keep short promotional notices out of prime slots, especially
            # when the only connection is the uploader.
            for i in np.flatnonzero(match | novel).tolist():
                if announcement(pool[i].get("title", "")):
                    base[i] -= 0.65
        for idx in np.flatnonzero(novel):
            if CONTINUATION.search(pool[idx].get("title", "")):
                base[idx] -= 0.4
        # A preview or test broadcast is a weak
        # introduction to a series, even with a good topic match.
        if intensity < 100:
            for i in np.flatnonzero(match | novel).tolist():
                if PREVIEW.search(pool[i].get("title", "")):
                    base[i] -= 0.46
        # Preferences can change order, never eligibility or discovery quota.
        for i, v in enumerate(pool):
            if PROMOTION.search(v.get("title", "")):
                base[i] -= 0.45
            if match[i]:
                base[i] += 0.55 * v.get("preference", 0)
        # A different ID can still be a reupload of a recent pick.
        similarity = np.array([v.get("recent_similarity", 0.0) for v in pool])
        if home is not None and intensity <= 50 and exposures:
            for i in np.flatnonzero(match).tolist():
                base[i] += (0.86 - 0.014 * intensity) * pool[i].get("series_match", 0.0)
                base[i] -= 0.50 * (pool[i].get("creator_gap") == 0)
                base[i] -= 0.50 * max(0.0, similarity[i] - 0.40)
        # A remix or a making-of may have a very different embedding.
        similarity = np.maximum(
            similarity, [float(v.get("recent_work", False)) for v in pool]
        )
        base -= np.clip((similarity - 0.66) * 3.2, 0, 1.0)
        # Keep a way to fill narrow mixes while giving other channels a turn.
        base -= np.array(
            [(0.62, 0.18, 0.07, 0.02, 0.0)[v.get("creator_gap", 4)] for v in pool]
        )
        if guided and home is not None:
            # Spread channels with deep reserves over several pages instead
            # of draining one-off creators on the first few refreshes.
            reserve = Counter(creators[i] for i in np.flatnonzero(novel))
            for i in np.flatnonzero(novel).tolist():
                reserve_bonus[i] += 0.075 * min(12, reserve[creators[i]] - 1)
        if older:
            base -= 1.5 * (novel & np.array([c in older for c in creators]))

        def explain(i: int) -> str:
            # Generate text only for the selected titles.
            if home is not None and match[i]:
                suffix = " • Familiar creator" if familiar[i] else " • New creator"
                return home[pool[i]["id"]][1] + suffix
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
            if guided and novel[i]:
                if pool[i].get("adjacent_angle") or pool[i].get("channel_subject"):
                    return "Explore a new angle • Familiar creator"
                return "Explore a new subject • Familiar creator"
            if gate is not None and novel[i]:
                reason += " · English audio"
            if older and creators[i] in older:
                return reason + " • Creator shown earlier"
            return reason + (" • Familiar creator" if familiar[i] else " • New creator")

        quota = np.array(list(quotas.values()))
        creators_array = np.array(creators, dtype=object)
        titles = np.array(
            [
                " ".join(v["title"].casefold().split()) if v.get("title") else v["id"]
                for v in pool
            ],
            dtype=object,
        )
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
        # Ease unfamiliar channels into familiar subjects over the first quarter.
        low = home is not None and intensity < 25
        new_left = (intensity * 12 + 12) // 25
        # Pace unfamiliar creators within the grounded slots independently
        # of subject novelty. A soft target never admits an ungrounded title.
        new_matches = 0
        creator_share = min(0.94, intensity / 50)
        familiar_left = 15 if low or guided else 3
        eligible = novel | match
        # One explicit subject can span many embedding centres and channels.
        # Count it once per selection, independently of those latent groups.
        subject_ids: dict[str, int] = {}
        subject = np.zeros(len(pool), dtype=int)
        if home:
            grouped = subject_groups(
                pool,
                creators,
                home,
                np.flatnonzero(match | (novel & familiar)).tolist(),
            )
            for i, tag in grouped.items():
                subject[i] = subject_ids.setdefault(tag, len(subject_ids) + 1)
        usage = np.zeros(len(subject_ids) + 1)
        leads = np.array([min(3, v.get("recent_leads", 0)) for v in pool])
        openings = np.array([min(3, v.get("recent_openings", 0)) for v in pool])
        # Independent catalogue entries can be drowned out by bulk feeds.
        # Offer a first look, without draining the smaller source each page.
        independent = np.array([v.get("source") == "independent" for v in pool])
        introductions = 0
        pacing: dict[str, tuple[int, list[int]]] = {}
        for i, v in enumerate(pool):
            for name, limit in v.get("pace", {}).items():
                pacing.setdefault(name, (limit, []))[1].append(i)
        pace_counts: Counter[str] = Counter()
        if pacing:
            # Keep recent picks in reserve, then prefer an older untouched
            # suggestion over flooding the page with a reduced subject.
            latest = pool[0].get("last_page", previous.max())
            rotation_penalty = np.where(
                previous > 0, 9.0 + 0.65 * np.maximum(0, previous - (latest - 25)), 0
            )
            rotation_penalty += 35 * ((previous > 0) & (previous > latest - 13))
            rotation_penalty += 30 * ((previous > 0) & (previous > latest - 9))
        chosen: list[tuple[str, str]] = []
        positions: dict[int, list[int]] = {}
        masked: set[str] = set()
        for _ in range(15):
            eligible &= (redundancy <= 0.94) & (categories[category] < quota[category])
            if not eligible.any():
                break
            if low and not new_left:
                eligible &= familiar
                if not eligible.any():
                    break
            if home is not None and not familiar_left:
                eligible &= ~familiar | novel
                if not eligible.any():
                    break
            scores = base - 0.34 * redundancy
            # Keep deep catalogues from owning the first row. Conserve
            # scarce creators further down without deciding the headliners.
            scores += min(1.0, len(chosen) / 4) * reserve_bonus
            scores -= 0.15 * counts[nearest]
            scores -= 0.09 * families[family]
            # Interleave the two buckets. Never overfill one to mask a shortage.
            due = (len(chosen) + 1) * quotas["new"] / 15 - categories[groups["new"]]
            scores += 3 * (novel == (due >= 0.5))
            # Spread familiar creators across the list when comparable
            # unseen alternatives exist. Never sacrifice a new ID for spacing.
            if home is not None and intensity <= 50:
                matched = categories[groups["match"]]
                seek_new = (matched + 1) * creator_share - new_matches >= 0.5
                scores += (0.34 + 0.012 * intensity) * (match & (familiar != seek_new))
                if guided and seek_new:
                    scores -= 0.30 * (match & ~familiar & (home_scores < 0.92))
            elif home is not None and (3 - familiar_left) * 5 + 2 > len(chosen):
                scores -= 1.8 * familiar
            # Rotate the first screen even when deep channels can supply
            # every page. These penalties never make an item ineligible.
            if len(chosen) < 2:
                scores -= 0.46 * openings
            if len(chosen) < 5:
                scores -= 0.32 * leads
            if subject_ids:
                scores -= (1.05 if len(chosen) < 5 else 0.28) * usage[subject]
            if 50 < intensity < 100:
                scores += (0.25 if not introductions else -0.11) * (independent & novel)
            for name, (limit, indices) in pacing.items():
                if pace_counts[name] >= limit:
                    scores[indices] -= (24 if limit == 3 else 66) + 3 * (
                        pace_counts[name] - limit
                    )
                elif len(chosen) < 5:
                    scores[indices] -= 0.18 if limit == 3 else 0.85
            scores -= rotation_penalty
            scores[~eligible] = -np.inf
            j = int(scores.argmax())
            if not familiar[j]:
                new_left -= 1
                if match[j]:
                    new_matches += 1
            if familiar[j] and not novel[j]:
                familiar_left -= 1
            positions.setdefault(int(category[j]), []).append(len(chosen))
            if pool[j].get("title", "").count("█") >= 3:
                masked.add(pool[j]["id"])
            chosen.append((pool[j]["id"], explain(j)))
            categories[category[j]] += 1
            pace_counts.update(pool[j].get("pace", {}).keys())
            if independent[j] and novel[j]:
                introductions += 1
            if subject[j]:
                usage[subject[j]] += 1
            if nearest[j] >= 0:
                counts[nearest[j]] += 1
            if family[j]:
                families[family[j]] += 1
            eligible &= (creators_array != creators[j]) & (titles != titles[j])
            redundancy = np.maximum(redundancy, vectors @ vectors[j])
    # Move obscured titles down in their own bucket without changing
    # discovery spacing, page membership or later refreshes.
    if masked:
        for slots in positions.values():
            ordered = sorted(
                (chosen[i] for i in slots), key=lambda pick: pick[0] in masked
            )
            for i, pick in zip(slots, ordered, strict=True):
                chosen[i] = pick
    return chosen
