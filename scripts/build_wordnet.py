"""Compile an offline noun graph with the original WordNet 3.0 notice."""

import hashlib
import sqlite3
import zipfile
from pathlib import Path

import httpx

URL = "https://raw.githubusercontent.com/nltk/nltk_data/gh-pages/packages/corpora/wordnet.zip"
DIGEST = "cbda5ea6eef7f36a97a43d4a75f85e07fccbb4f23657d27b4ccbc93e2646ab59"


def compile_graph(folder: Path) -> None:
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / "wordnet.zip"
    if not path.exists():
        download = httpx.get(URL, timeout=60)
        download.raise_for_status()
        if hashlib.sha256(download.content).hexdigest() != DIGEST:
            raise ValueError("Unexpected dictionary")
        path.write_bytes(download.content)
    if hashlib.sha256(path.read_bytes()).hexdigest() != DIGEST:
        raise ValueError("Dictionary integrity error")
    dest = folder / "wordnet.sqlite"
    tmp = dest.with_suffix(".tmp")
    with zipfile.ZipFile(path) as z:
        license_text = z.read("wordnet/LICENSE")
        (folder / "WORDNET-LICENSE.txt").write_bytes(license_text)
        db = sqlite3.connect(tmp)
        try:
            db.executescript("""DROP TABLE IF EXISTS concepts; DROP TABLE IF EXISTS edges; DROP TABLE IF EXISTS names; DROP TABLE IF EXISTS notice;
   CREATE TABLE concepts(id INTEGER PRIMARY KEY, label TEXT);
   CREATE TABLE names(label TEXT PRIMARY KEY,id INTEGER) WITHOUT ROWID;
   CREATE TABLE edges(source INTEGER, target INTEGER, relation TEXT);
   CREATE TABLE notice(text TEXT);""")
            db.execute("INSERT INTO notice VALUES(?)", (license_text.decode(),))
            with z.open("wordnet/index.noun") as source:
                for row in source:
                    if row.startswith(b" "):
                        continue
                    fields = row.decode().split()
                    db.execute(
                        "INSERT INTO names VALUES(?,?)",
                        (fields[0].replace("_", " "), int(fields[-int(fields[2])])),
                    )
            with z.open("wordnet/data.noun") as source:
                for row in source:
                    if row.startswith(b" "):
                        continue
                    fields = row.decode().split("|")[0].split()
                    idx = int(fields[0])
                    label = fields[4].replace("_", " ")
                    db.execute("INSERT INTO concepts VALUES(?,?)", (idx, label))
                    offset = 4 + 2 * int(fields[3], 16)
                    for ptr in range(int(fields[offset])):
                        start = offset + 1 + 4 * ptr
                        relation, target, part = fields[start : start + 3]
                        if part == "n" and relation in (
                            "@",
                            "~",
                            "%p",
                            "#p",
                            ";c",
                            "-c",
                        ):
                            db.execute(
                                "INSERT INTO edges VALUES(?,?,?)",
                                (idx, int(target), relation),
                            )
            db.execute("CREATE INDEX neighbors ON edges(source)")
            db.commit()
            print(
                "WordNet concepts",
                db.execute("SELECT COUNT(*) FROM concepts").fetchone()[0],
            )
        finally:
            db.close()
    tmp.replace(dest)


if __name__ == "__main__":
    compile_graph(Path("artifacts"))
