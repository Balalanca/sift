"""Offline, version-pinned multilingual sentence encoder. No network during inference."""

import os
import sqlite3
import sys
from collections.abc import Callable
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from typing import Any

REVISION = "e8f8c211226b894fcb81acc59f3b34ba3efd5f42"
FILES = {
    "onnx/model_quint8_avx2.onnx": (
        118453870,
        "98a01d88b7de996cdea58c32ca71208c09968d143798814b2ea09d3439dc334f",
    ),
    "tokenizer.json": (
        9081518,
        "2c3387be76557bd40970cec13153b3bbf80407865484b209e655e5e4729076b8",
    ),
}
ROOT = (
    Path(sys.executable).parent / "encoder"
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[2] / "artifacts/encoder"
)


def valid(path: Path, meta: tuple[int, str]) -> bool:
    if not path.is_file() or path.stat().st_size != meta[0]:
        return False
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024**2), b""):
            h.update(chunk)
    return h.hexdigest() == meta[1]


@lru_cache(maxsize=1)
def verified() -> bool:
    return all(valid(ROOT / name, meta) for name, meta in FILES.items())


@lru_cache(maxsize=1)
def runtime() -> tuple[Any, Any]:
    if not verified():
        raise ValueError("Missing or corrupt local encoder")
    import onnxruntime as ort
    from tokenizers import Tokenizer

    os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
    tok = Tokenizer.from_file(str(ROOT / "tokenizer.json"))
    tok.enable_padding(pad_id=1, pad_token="<pad>")
    tok.enable_truncation(max_length=128)
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = min(4, os.cpu_count() or 1)
    opts.inter_op_num_threads = 1
    return tok, ort.InferenceSession(
        str(ROOT / next(iter(FILES))),
        sess_options=opts,
        providers=["CPUExecutionProvider"],
    )


class EncoderUnavailable(RuntimeError):
    """The locally packaged inference provider failed to start."""


def embed(texts: list[str]) -> Any:
    import numpy as np

    try:
        tok, model = runtime()
    except Exception as exc:
        raise EncoderUnavailable("Local encoder unavailable") from exc
    result = np.empty((len(texts), 384), dtype=np.float32)
    order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
    for start in range(0, len(texts), 32):
        batch = order[start : start + 32]
        enc = tok.encode_batch([texts[i] for i in batch])
        ids = np.asarray([t.ids for t in enc], dtype=np.int64)
        mask = np.asarray([t.attention_mask for t in enc], dtype=np.int64)
        feed = {
            "input_ids": ids,
            "attention_mask": mask,
            "token_type_ids": np.zeros_like(ids),
        }
        hidden = model.run(
            None, {key.name: feed[key.name] for key in model.get_inputs()}
        )[0]
        sums = (hidden * mask[:, :, None].astype(np.float32)).sum(axis=1)
        result[batch] = sums / np.maximum(
            np.linalg.norm(sums, axis=1, keepdims=True), 1e-8
        )
    return result


def installed() -> bool:
    if not all((ROOT / name).is_file() for name in FILES):
        return False
    try:
        runtime()
    except Exception:
        # A missing DLL, bad download or unsupported CPU must leave the lite path usable.
        return False
    return True


def cached(
    db: sqlite3.Connection,
    texts: list[str],
    progress: Callable[[str], None] = lambda _: None,
) -> Any:
    """Content-addressed, model-specific, local-only float32 vectors."""
    import numpy as np

    keys = [sha256((REVISION + t).encode()).hexdigest() for t in texts]
    unique = dict(zip(keys, texts, strict=True))
    found = {}
    ids = list(unique)
    for pos in range(0, len(ids), 400):
        chunk = ids[pos : pos + 400]
        query = (
            "SELECT digest,vector FROM embeddings WHERE digest IN ("
            + ",".join("?" * len(chunk))
            + ")"
        )
        for key, blob in db.execute(query, chunk):
            if len(blob) != 384 * 4:
                continue
            vector = np.frombuffer(blob, dtype="<f4")
            if 0.99 < float(np.linalg.norm(vector)) < 1.01:
                found[key] = vector
    missing = [key for key in ids if key not in found]
    for pos in range(0, len(missing), 128):
        progress(f"Encoding {pos:,} of {len(missing):,} titles")
        batch = missing[pos : pos + 128]
        values = embed([unique[k] for k in batch])
        found.update(zip(batch, values, strict=True))
        db.executemany(
            "INSERT OR REPLACE INTO embeddings VALUES(?,?)",
            [(k, found[k].astype("<f4").tobytes()) for k in batch],
        )
    return (
        np.stack([found[k] for k in keys])
        if keys
        else np.empty((0, 384), dtype=np.float32)
    )
