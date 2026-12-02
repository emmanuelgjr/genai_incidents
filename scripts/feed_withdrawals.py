"""Append-only ledger of feed objects withdrawn from the STIX/TAXII exports.

R02 / user ruling D184 RU-08(b): v2.14.0 dropped 12 `x-genai-incident` SDOs, 1,967
relationships and 4 attack-patterns from the bundle with nothing to tell a
consumer. STIX 2.1 has a mechanism for this: re-publish the SAME id with
``revoked: true`` and a later ``modified``. ``export_stix.build_bundle`` emits
one such tombstone for every ledger entry whose id is not live again.

The ledger is ``data/feed_withdrawals.json`` and is DERIVED, never hand-edited:
this script compares the previous release's published bundle with the current
one and appends what disappeared. Nothing here touches the network; the two
bundle files are arguments (the previous one comes from the release asset or
from ``git archive <tag>`` + ``python scripts/export_stix.py``). Append-only,
like IDs and tombstones (invariant 9): an id already in the ledger is never
rewritten or removed.

    python scripts/feed_withdrawals.py --previous prev.stix.json \
        --current data/incidents.stix.json --version 2.14.0 --date 2026-11-30

Ledger shape::

    {"schema": 1, "withdrawals": [
        {"version": "2.14.0", "date": "2026-11-30", "reason": "...",
         "objects": [{"id", "type", "created", "modified", ...type-specific}]}]}

``modified`` in an entry is the last version the previous release published;
the tombstone's own ``modified`` is computed at export time (see export_stix).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LEDGER = ROOT / "data" / "feed_withdrawals.json"

# Per type: the properties a tombstone must keep to remain a valid object.
_KEEP = {
    "x-genai-incident": ("name", "x_incident_id"),
    "attack-pattern": ("name", "external_references"),
    "vulnerability": ("name", "external_references"),
    "relationship": ("relationship_type", "source_ref", "target_ref"),
}


def load(path: Path = LEDGER) -> dict:
    if not path.exists():
        return {"schema": 1, "withdrawals": []}
    return json.loads(path.read_text(encoding="utf-8"))


def ledger_ids(ledger: dict) -> set[str]:
    return {o["id"] for w in ledger["withdrawals"] for o in w["objects"]}


def derive(previous: dict, current: dict, version: str, date: str,
           reason: str, ledger: dict) -> dict:
    """Return ``ledger`` with a new withdrawal block for objects in ``previous``
    that are absent from ``current``. Ids already revoked in ``previous`` or
    already in the ledger are skipped (append-only, idempotent)."""
    cur = {o["id"] for o in current["objects"]}
    seen = ledger_ids(ledger)
    out = []
    for o in previous["objects"]:
        if o["id"] in cur or o["id"] in seen or o.get("revoked"):
            continue
        if o["type"] not in _KEEP:
            continue  # identity etc.: never withdrawn by this mechanism
        e = {"id": o["id"], "type": o["type"], "created": o["created"],
             "modified": o["modified"]}
        for k in _KEEP[o["type"]]:
            if k in o:
                e[k] = o[k]
        out.append(e)
    if out:
        out.sort(key=lambda e: (e["type"], e["id"]))
        ledger["withdrawals"].append(
            {"version": version, "date": date, "reason": reason, "objects": out})
    return ledger


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--previous", required=True, type=Path)
    ap.add_argument("--current", required=True, type=Path)
    ap.add_argument("--version", required=True)
    ap.add_argument("--date", required=True, help="release date, YYYY-MM-DD")
    ap.add_argument("--reason", required=True)
    ap.add_argument("--ledger", type=Path, default=LEDGER)
    a = ap.parse_args()
    prev = json.loads(a.previous.read_text(encoding="utf-8"))
    cur = json.loads(a.current.read_text(encoding="utf-8"))
    ledger = load(a.ledger)
    n0 = len(ledger_ids(ledger))
    derive(prev, cur, a.version, a.date, a.reason, ledger)
    a.ledger.write_text(json.dumps(ledger, indent=1, ensure_ascii=False) + "\n",
                        encoding="utf-8", newline="\n")
    print(f"[withdrawals] ledger {n0} -> {len(ledger_ids(ledger))} objects")


if __name__ == "__main__":
    main()
