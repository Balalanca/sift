"""Short diagnostic runs must not count as complete daily samples."""

import json
import runpy
from collections import Counter
from pathlib import Path


def test_daily_coverage(tmp_path, capsys):
    replay = runpy.run_path(
        str(Path(__file__).resolve().parents[2] / "experiments/reliability.py")
    )

    def page(mix):
        return dict(
            mix=mix,
            size=15,
            repeated=0,
            same_title=0,
            returning=0,
            wrong_mix=False,
            double=0,
            ms=50,
        )

    batches = {str(mix): [page(mix)] * 20 for mix in replay["SETTINGS"]}
    batches["slider"] = [page(mix) for mix in replay["SLIDER"]]
    for day, hour in ((1, 10), (1, 11), (2, 10), (3, 10)):
        if day == 2:
            batches["50"].pop()
        if day == 3:
            batches["50"].append(page(50))
            batches["slider"].reverse()
        report = dict(
            start=f"2026-01-0{day}T{hour}:00:00+00:00",
            installed="fixture",
            source="fixture",
            integrity=True,
            package_matches=True,
            pages=batches,
        )
        (tmp_path / f"2026010{day}T{hour}0000Z.json").write_text(
            json.dumps(report), encoding="utf-8"
        )
    replay["summary"](tmp_path)
    output = capsys.readouterr().out
    assert "Distinct UTC dates sampled 3" in output
    assert "UTC dates with all 213 attempts 1" in output


def test_opening_stats_only_record_counts():
    replay = runpy.run_path(
        str(Path(__file__).resolve().parents[2] / "experiments/reliability.py")
    )
    counts = Counter()
    picks = [
        dict(creator=f"Studio {i}", reason="Repeated interest · Glazing • New creator")
        for i in range(6)
    ]
    picks[0]["reason"] = "Explore a new subject • Familiar creator"
    picks[1]["reason"] = "Repeated interest · Glazing • Familiar creator"
    assert replay["opening_stats"](picks, counts) == dict(
        distinct_leads=5, most_leads=1, repeated_interests=3
    )
    assert replay["opening_stats"](picks[::-1], counts) == dict(
        distinct_leads=6, most_leads=2, repeated_interests=4
    )
