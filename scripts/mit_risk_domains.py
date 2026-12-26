"""MIT AI risk domains on published entries (plan U13, ruling D222).

The AI Incident Database (AIID) publishes an automated MIT classification of its incidents. Its risk
domain reaches us as one `mit-risk-domain:*` tag per incident in `ingest/aiid_full.json`.
`merge_and_dedupe.py` calls `attach` as its last step on the finished rows, for the same reasons as
the MIT harm ratings: nothing in the build can read the field, and each row's labels are looked up from
its own AIID ids, so merging or splitting rows can neither lose a label nor leave one on the wrong row.
The field does not move `updated` itself, but the tag with the same label does while it stays.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "ingest" / "aiid_full.json"
TAG_PREFIX = "mit-risk-domain:"
_AIID = re.compile(r"AIID-([1-9]\d*)")

# The only copy in code. The schema enum must equal it (tests/test_mit_risk_domains.py). `slug` of
# each name is the text after TAG_PREFIX in AIID's tag, which is how a tag finds its name.
DOMAINS = (
    "1. Discrimination and Toxicity",
    "2. Privacy & Security",
    "3. Misinformation",
    "4. Malicious Actors & Misuse",
    "5. Human-Computer Interaction",
    "6. Socioeconomic & Environmental Harms",
    "7. AI system safety, failures, and limitations",
)


def slug(name: str) -> str:
    """As scripts/ingest_aiid_snapshot.py::build_entry writes the tag."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


_BY_TAG = {TAG_PREFIX + slug(d): d for d in DOMAINS}


def load(path: Path = SNAPSHOT) -> dict[int, str]:
    """{AIID id: domain}. A missing file means no labels. A tag that is not one of the seven, or two
    tags on one incident, raises: guessing or skipping it would publish a wrong or missing label."""
    if not path.exists():
        return {}
    out: dict[int, str] = {}
    for r in json.loads(path.read_text(encoding="utf-8")):
        tags = [t for t in r.get("tags") or [] if str(t).startswith(TAG_PREFIX)]
        if not tags:
            continue
        m = _AIID.fullmatch(str(r.get("source_id")))
        if len(tags) != 1 or tags[0] not in _BY_TAG or not m or int(m.group(1)) in out:
            raise ValueError(f"{path.name}: {r.get('source_id')}: expected one known MIT risk domain tag "
                             f"on one row per AIID incident, got {tags}")
        out[int(m.group(1))] = _BY_TAG[tags[0]]
    return out


def records(row: dict, labels: dict[int, str]) -> list[dict]:
    """The field's value for one row: a record per labelled AIID id in its source_ids, ascending."""
    ids = sorted({int(m.group(1)) for s in row.get("source_ids") or [] if (m := _AIID.fullmatch(s))})
    return [{"aiid_id": i, "domain": labels[i]} for i in ids if i in labels]


def attach(rows: list[dict], labels: dict[int, str]) -> int:
    """Set `mit_risk_domains` on every row that cites a labelled incident; clear it everywhere else.
    A retained row (no source supplies it any more) keeps what it was published with."""
    n = 0
    for row in rows:
        if row.get("source_status") != "retained":
            row.pop("mit_risk_domains", None)  # rows can arrive with the last build's copy
            if found := records(row, labels):
                row["mit_risk_domains"] = found
        n += "mit_risk_domains" in row
    return n
