"""Check release inputs and generate the extension-only ZIP and sidecar hashes."""

import json
from hashlib import file_digest
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path("artifacts")
extension = Path("extension/dist")
version = json.loads((extension / "manifest.json").read_text(encoding="utf-8"))[
    "version"
]
if version != "0.9.7":
    raise ValueError("Check the version in the Windows build scripts")
prefix = f"Sift-{version}"
portable = root / f"{prefix}.zip"
installer = root / f"{prefix}-Setup.exe"
browser = root / f"{prefix}-extension.zip"
allowed = {
    "manifest.json",
    "popup.html",
    "privacy.html",
    "youtube.png",
    "sift.png",
    "popup.css",
    "popup.js",
    "content.js",
    "background.js",
}
if {p.name for p in extension.iterdir()} != allowed:
    raise ValueError("Review the extension package contents")
with (
    ZipFile(portable) as package,
    ZipFile(browser, "w", compression=ZIP_DEFLATED) as out,
):
    for name in sorted(allowed):
        data = (extension / name).read_bytes()
        if data != package.read(f"Sift/extension/{name}"):
            raise ValueError(f"Stale package file {name}")
        out.writestr(name, data)
    for name in [
        "wordnet.sqlite",
        "WORDNET-LICENSE.txt",
        "THIRD-PARTY.txt",
        "Sift.exe",
        "native.json",
        "Setup.html",
        "START-HERE.txt",
        "encoder/onnx/model_quint8_avx2.onnx",
    ]:
        if package.getinfo("Sift/" + name).file_size == 0:
            raise ValueError(name)
items = [portable, browser]
if installer.exists() and installer.stat().st_mtime >= portable.stat().st_mtime:
    items.append(installer)
for name in ["INSTALLATION.md", "RELEASE_NOTES.md"]:
    path = root / name
    path.write_bytes((Path("docs") / name).read_bytes())
    items.append(path)
lines = []
for item in items:
    with item.open("rb") as stream:
        lines.append(f"{file_digest(stream, 'sha256').hexdigest()}  {item.name}")
(root / "SHA256SUMS.txt").write_text(
    "\n".join(lines) + "\n", encoding="ascii", newline="\n"
)
print(*lines, sep="\n")
