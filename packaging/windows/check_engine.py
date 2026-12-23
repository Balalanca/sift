"""Compare trusted local PyInstaller output with the source being released."""

import marshal
import sys
from pathlib import Path

from PyInstaller.archive.readers import CArchiveReader


def check_engine(executable: Path) -> None:
    bundle = CArchiveReader(str(executable))
    modules = bundle.open_embedded_archive("PYZ.pyz")
    for path in sorted(Path("backend/sift").glob("*.py")):
        # Windows starts via launch.py. __main__ is the development CLI.
        if path.stem == "__main__":
            continue
        name = "sift" if path.stem == "__init__" else f"sift.{path.stem}"
        if name not in modules.toc:
            raise ValueError(f"Missing packaged module {name}")
        actual = modules.extract(name)
        expected = compile(
            path.read_bytes(), actual.co_filename, "exec", dont_inherit=True, optimize=0
        )
        if expected != actual:
            raise ValueError(f"Stale packaged module {name}. Rebuild the engine.")
    launcher = Path("packaging/windows/launch.py")
    actual = marshal.loads(bundle.extract("launch"))
    if (
        compile(
            launcher.read_bytes(),
            actual.co_filename,
            "exec",
            dont_inherit=True,
            optimize=0,
        )
        != actual
    ):
        raise ValueError("Stale Windows launcher. Rebuild the engine.")


if __name__ == "__main__":
    check_engine(Path(sys.argv[1]))
    print("Bundled Sift modules and launcher match source.")
