"""Collect bundled distribution notices for local preview review."""

import sys
from importlib.metadata import distributions
from pathlib import Path

target = Path(sys.argv[1]) / "THIRD-PARTY.txt"
with target.open("w", encoding="utf-8") as out:
    out.write(
        "Multilingual encoder and tokenizer • Apache-2.0\nhttps://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2/tree/e8f8c211226b894fcb81acc59f3b34ba3efd5f42\nOriginal quantized ONNX weights, unchanged.\n"
    )
    for name in ("LICENSE", "ThirdPartyNotices.txt"):
        path = Path(sys.prefix) / "Lib/site-packages/onnxruntime" / name
        if path.exists():
            out.write(path.read_text(encoding="utf-8", errors="replace"))
    out.write((Path(sys.base_prefix) / "LICENSE.txt").read_text(encoding="utf-8"))
    for package in sorted(distributions(), key=lambda d: d.name.lower()):
        print("\n", package.name, package.version, file=out)
        print(
            package.metadata.get("License-Expression")
            or package.metadata.get("License", ""),
            file=out,
        )
        for file in package.files or ():
            if file.name.lower().startswith(
                ("license", "copying", "notice")
            ) and ".dist-info" in str(file):
                out.write(file.locate().read_text(encoding="utf-8", errors="replace"))
