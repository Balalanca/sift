"""Specify exact shipped paths so uninstall never recursively removes a user's folder."""

from pathlib import Path

root = Path("artifacts/v097/dist/Sift")
if not (root / "Sift.exe").is_file():
    raise RuntimeError("Missing Sift executable")
entries = sorted(root.rglob("*"), key=lambda p: (-len(p.parts), p.name))
with Path("artifacts/v097/uninstall-files.nsh").open("w", encoding="utf-8-sig") as out:
    for entry in entries:
        relative = str(entry.relative_to(root))
        if any(ch in relative for ch in '$"\n\r*?') or entry.is_symlink():
            raise ValueError(relative)
        command = "RMDir" if entry.is_dir() else "Delete"
        print(f'{command} "$INSTDIR\\{relative}"', file=out)
