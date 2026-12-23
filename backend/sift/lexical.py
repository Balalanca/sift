"""Sparse title comparisons without importing the training stack on refresh."""

import re
from collections import Counter
from typing import Any

from .stop_words import ENGLISH_STOP_WORDS


def terms(title: str, mode: str) -> Counter[str]:
    text = title.lower()
    if mode == "series":
        words = [
            w for w in re.findall(r"\b\w\w+\b", text) if w not in ENGLISH_STOP_WORDS
        ]
        counts = Counter(words)
        counts.update(a + " " + b for a, b in zip(words, words[1:], strict=False))
        return counts
    low = 3 if mode == "novelty" else 2
    return Counter(
        padded[j : j + n]
        for padded in (" " + word + " " for word in text.split())
        for n in range(low, min(4, len(padded)) + 1)
        for j in range(len(padded) - n + 1)
    )


def matrix(titles: list[str], mode: str) -> Any:
    """L2-normalized term counts for novelty, TF-IDF for votes and series."""
    import numpy as np
    from scipy.sparse import csr_matrix

    vocabulary: dict[str, int] = {}
    indices = []
    values = []
    offsets = [0]
    for title in titles:
        for term, count in terms(title, mode).items():
            indices.append(vocabulary.setdefault(term, len(vocabulary)))
            values.append(count)
        offsets.append(len(indices))
    result = csr_matrix(
        (values, indices, offsets),
        shape=(len(titles), len(vocabulary)),
        dtype=np.float64,
    )
    if not values:
        return result
    if mode != "novelty":
        cap = 30000 if mode == "series" else 10000
        if len(vocabulary) > cap:
            ordered = np.array([vocabulary[t] for t in sorted(vocabulary)])
            freq = np.asarray(result.sum(axis=0)).ravel()[ordered].astype(np.int64)
            result = result[:, ordered[(-freq).argsort()[:cap]]]
        df = np.bincount(result.indices, minlength=result.shape[1])
        idf = np.log((len(titles) + 1) / (df + 1)) + 1
        if mode == "series":
            result.data = 1 + np.log(result.data)
        result.data *= idf[result.indices]
    lengths = np.sqrt(np.asarray(result.multiply(result).sum(axis=1)).ravel())
    lengths[lengths == 0] = 1
    result.data /= np.repeat(lengths, np.diff(result.indptr))
    return result
