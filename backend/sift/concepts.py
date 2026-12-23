"""Local graph walks. Only publicly sourced labels are returned."""

import re
import sqlite3
from contextlib import closing

from .encoder import ROOT

GRAPH = ROOT.parent / "wordnet.sqlite"


def expand(topic: str, limit: int = 12) -> list[str]:
    if not GRAPH.is_file():
        return []
    normalized = " ".join(topic.casefold().split())
    try:
        with closing(
            sqlite3.connect(GRAPH.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)
        ) as db:
            if not normalized:
                return [
                    r[0]
                    for r in db.execute(
                        "SELECT label FROM concepts WHERE length(label) BETWEEN 4 AND 30 ORDER BY random() LIMIT ?",
                        (limit,),
                    )
                    if re.fullmatch(r"[a-zA-Z '-]+", r[0])
                ]
            row = db.execute(
                "SELECT id FROM names WHERE label=?", (normalized,)
            ).fetchone()
            if not row:
                return []
            # Descendants, parts, field and parent. A second hop finds siblings.
            rows = db.execute(
                """WITH paths AS (
    SELECT target, CASE relation WHEN '~' THEN 0 WHEN '%p' THEN 1 ELSE 2 END priority FROM edges WHERE source=?
    UNION ALL SELECT b.target,3 FROM edges a JOIN edges b ON a.target=b.source WHERE a.source=? AND a.relation='@' AND b.relation='~')
    SELECT label FROM paths JOIN concepts ON target=id WHERE id!=? GROUP BY id ORDER BY min(priority),length(label),label LIMIT 80""",
                (row[0],) * 3,
            )
            return list(
                dict.fromkeys(
                    r[0]
                    for r in rows
                    if re.fullmatch(r"[a-zA-Z '-]{3,48}", r[0])
                    and r[0].casefold() != normalized
                )
            )[:limit]
    except sqlite3.Error:
        return []
