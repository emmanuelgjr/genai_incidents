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

    make feed-withdrawals PREV_TAG=v2.14.0 VERSION=2.15.0 DATE=2026-12-15 REASON="..."
    # or: python scripts/feed_withdrawals.py --previous-tag v2.14.0 --version ... --date ... --reason ...

CUT-TIME / MAINTENANCE TOOL, never part of the deterministic build: the build
only READS the committed ledger and needs no tags or history (CI checkouts may
be shallow). Run it once per cut, in the release-cut checklist step that builds
the release (docs/VERSIONING.md step 3), with the PREVIOUS release's tag and the
version/date being cut, then commit the ledger change with the cut. It exits
non-zero if the tag is missing. Committed ledger blocks are never rewritten
(tests/test_export_stix.py compares the committed ledger with the commit named by
GENAI_LEDGER_BASELINE / GENAI_OVERRIDE_BASELINE, else origin/main; validate.yml
sets GENAI_LEDGER_BASELINE per event: HEAD^1 on a PR, `github.event.before` on a
push, origin/main on a dispatch. Locally, without either variable, it compares
with origin/main; it skips when that commit has no ledger).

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


def check_append_only(old: dict, new: dict) -> list[str]:
    """Violations of append-only: every block and object in ``old`` must be
    present and unchanged in ``new`` (same order, as a prefix)."""
    errs = []
    ob, nb = old.get("withdrawals", []), new.get("withdrawals", [])
    if nb[:len(ob)] != ob:
        gone = ledger_ids(old) - ledger_ids(new)
        errs.append(f"existing ledger blocks changed or removed ({len(gone)} object ids missing)")
    return errs


def bundle_from_tag(tag: str) -> dict:
    """Build the STIX bundle of release ``tag`` from ``git archive`` and that
    tag's own exporter. CUT-TIME ONLY: the deterministic build never calls this
    (it reads the committed ledger). Fails loudly if the tag is missing, which a
    shallow checkout without tags would be."""
    import subprocess, sys, tempfile, tarfile, io
    r = subprocess.run(["git", "rev-parse", "--verify", "--quiet", f"refs/tags/{tag}^{{commit}}"],
                       cwd=ROOT, capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"[withdrawals] FATAL: tag {tag!r} not found. Fetch tags (git fetch --tags --unshallow) "
                 "and rerun; refusing to guess a previous release.")
    arc = subprocess.run(["git", "archive", tag], cwd=ROOT, capture_output=True, check=True).stdout
    with tempfile.TemporaryDirectory() as d:
        tarfile.open(fileobj=io.BytesIO(arc)).extractall(d, filter="data")
        subprocess.run([sys.executable, "scripts/export_stix.py"], cwd=d, check=True,
                       stdout=subprocess.DEVNULL)
        return json.loads((Path(d) / "data" / "incidents.stix.json").read_text(encoding="utf-8"))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--previous", type=Path, help="previous release's bundle file")
    ap.add_argument("--previous-tag", help="or: build the previous bundle from this git tag (e.g. v2.14.0)")
    ap.add_argument("--current", type=Path, help="default: build from this checkout (python scripts/export_stix.py first)")
    ap.add_argument("--version", required=True)
    ap.add_argument("--date", required=True, help="release date, YYYY-MM-DD")
    ap.add_argument("--reason", required=True)
    ap.add_argument("--ledger", type=Path, default=LEDGER)
    a = ap.parse_args()
    if bool(a.previous) == bool(a.previous_tag):
        raise SystemExit("[withdrawals] give exactly one of --previous / --previous-tag")
    prev = (json.loads(a.previous.read_text(encoding="utf-8")) if a.previous
            else bundle_from_tag(a.previous_tag))
    cur = json.loads((a.current or ROOT / "data" / "incidents.stix.json").read_text(encoding="utf-8"))
    ledger = load(a.ledger)
    n0 = len(ledger_ids(ledger))
    derive(prev, cur, a.version, a.date, a.reason, ledger)
    a.ledger.write_text(json.dumps(ledger, indent=1, ensure_ascii=False) + "\n",
                        encoding="utf-8", newline="\n")
    print(f"[withdrawals] ledger {n0} -> {len(ledger_ids(ledger))} objects")


if __name__ == "__main__":
    main()
