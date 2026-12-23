"""Local Atlas corrections. Keep the learned observations intact."""

from collections import Counter
from collections.abc import Mapping
from copy import deepcopy
from functools import lru_cache

from .topics import ROOTS, SUBJECTS, normalized, pattern


def organize(
    source: list[dict], weights: Mapping[str, int], moves: dict[str, str]
) -> list[dict]:
    roots = {}
    detached = []
    for parent in deepcopy(source):
        key = parent["label"]
        parent["key"] = key
        parent["members"] = [key]
        children = []
        for child in parent.get("children", []):
            leaf = key + "/" + child["label"]
            child.update(key=leaf, members=[leaf])
            if weights.get(leaf) == -2 or moves.get(leaf) == "top":
                for field in ("support", "videos", "strength"):
                    if field in parent:
                        parent[field] = max(0, parent[field] - child.get(field, 0))
                parent["months"] = dict(
                    Counter(parent.get("months", {})) - Counter(child.get("months", {}))
                )
                parent.pop("days", None)
                if weights.get(leaf) != -2:
                    detached.append(child)
            else:
                children.append(child)
        parent["children"] = children
        if weights.get(key) != -2 and parent["strength"] > 0:
            roots[key] = parent
    for name, target in moves.items():
        if (
            name not in roots
            or target not in roots
            or target in moves
            or name == target
        ):
            continue
        group = roots[target]
        member = roots.pop(name)
        group["members"].append(name)
        for field in ("support", "videos", "strength"):
            group[field] = group.get(field, 0) + member.get(field, 0)
        group["months"] = dict(
            Counter(group.get("months", {})) + Counter(member.get("months", {}))
        )
        group.pop("days", None)
        group["lastDays"] = min(member.get("lastDays", 999), group.get("lastDays", 999))
        group["children"].append(member)
    return sorted([*roots.values(), *detached], key=lambda t: -t["strength"])


@lru_cache(maxsize=512)
def rule(key: str):
    root, _, child = key.partition("/")
    terms = SUBJECTS.get(root, ("", {}))[1].get(child)
    return ROOTS.get(root), pattern(terms) if terms else None, normalized(child)


def matches(key: str, text: str, creator: str) -> bool:
    parent, sub, name = rule(key)
    if not parent:
        return False
    if not name:
        return bool(parent.search(text))
    if sub:
        return bool(parent.search(text) and sub.search(text))
    return creator == name or creator == name + " topic" or text.startswith(name + " ")


def controls(
    rows: list[dict],
    weights: Mapping[str, int],
    atlas: list[dict],
    moves: dict[str, str],
    focus: str = "",
) -> list[dict]:
    if not weights and not focus:
        return rows
    # Match the original machine labels even after a rename, merge or split.
    children = {
        p["label"]: [p["label"] + "/" + c["label"] for c in p.get("children", [])]
        for p in atlas
    }
    relevant = set(weights) | ({focus} if focus else set()) | set(moves)
    relevant.update(x for root in list(relevant) for x in children.get(root, []))
    result = []
    for v in rows:
        t = normalized(v["title"])
        creator = normalized(v["creator"])
        hits = {k for k in relevant if matches(k, t, creator)}
        for key in tuple(hits):
            root, sep, _ = key.partition("/")
            if sep:
                if moves.get(key) == "top":
                    hits.discard(root)
                else:
                    hits.add(root)
        hits.update(
            moves[k]
            for k in tuple(hits)
            if k in moves and moves[k] != "top" and moves[k] not in moves
        )
        if focus and focus not in hits:
            continue
        values = [weights[k] for k in hits if k in weights]
        if -2 in values:
            continue
        if values:
            v["preference"] = max(-1, min(1, sum(values)))
        result.append(v)
    return result
