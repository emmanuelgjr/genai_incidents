"""MIT harm-severity ratings on published entries (plan U6, ruling D210).

`merge_and_dedupe.py` calls `attach` as its last step on the finished rows, from the committed file
`ingest/mit_harm_severity.json`. Two things follow from doing it last:

* nothing in the build can read the ratings, so they cannot influence `severity`, `corpus`, `tier`,
  `confidence`, `attack_vector`, tags or any taxonomy code;
* ratings are looked up from the row's own AIID ids every time, so merging or splitting rows can
  neither lose a rating nor leave one on the wrong row.

Like the other values set in that step, a rating does not move an entry's `updated` date: upstream
re-rates incidents on its own schedule, and the entry's own facts have not changed. Each record has a
`retrieved` date instead.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "ingest" / "mit_harm_severity.json"
_AIID = re.compile(r"AIID-([1-9]\d*)")


def load(path: Path = SNAPSHOT) -> dict[int, dict]:
    """{AIID id: record}. A missing file means no ratings; an unreadable or odd one raises."""
    if not path.exists():
        return {}
    records = json.loads(path.read_text(encoding="utf-8"))["records"]
    out = {int(k): r for k, r in records.items()}
    for k, r in out.items():
        if r.get("aiid_id") != k:
            raise ValueError(f"{path.name}: record {k} says it rates incident {r.get('aiid_id')}")
    return out


def attach(rows: list[dict], records: dict[int, dict]) -> int:
    """Set `harm_severity` on every row that cites a rated incident; clear it everywhere else."""
    n = 0
    for row in rows:
        row.pop("harm_severity", None)  # rows carried over from the last build arrive with an old copy
        ids = sorted({int(m.group(1)) for s in row.get("source_ids") or [] if (m := _AIID.fullmatch(s))})
        found = [json.loads(json.dumps(records[i])) for i in ids if i in records]
        if found:
            row["harm_severity"] = found
            n += 1
    return n
