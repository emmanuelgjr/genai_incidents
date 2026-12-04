"""W6 / audit R32: re-derive ``ingest/aiid_full.json``'s ``mitre_atlas`` after the
``scrape_aiid.TAXONOMY_RULES`` ``hallucinat`` rule stopped emitting AML.T0058.

Why this is exact, not a hand edit. ``ingest_aiid_snapshot.py`` labels each row with
``scrape_aiid.map_taxonomy()``, whose ``mitre_atlas`` is the UNION of the ``mitre_atlas``
lists of every rule whose pattern matches; no other output of ``map_taxonomy`` (owasp_llm,
owasp_asi, attack_vector) depends on that list. Before W6/R32 exactly one rule emitted
``AML.T0058`` (the ``hallucinat`` rule); after it, none does (asserted below, fail closed).
So re-running the ingest on the SAME snapshot with the fixed rules changes ``mitre_atlas``
by removing ``AML.T0058`` and nothing else. That is what this script writes. The snapshot is
not cached in the repo (``ingest/_cache`` is untracked), and a fresh fetch would pull a newer
weekly snapshot and move unrelated rows, so the re-derivation is done on the committed file.

Byte format matches ``ingest_aiid_snapshot.main()``: ``json.dumps(rows, indent=2,
ensure_ascii=False)``, UTF-8, no trailing newline. Idempotent: a second run changes nothing.
Offline; no network; no model call.

    python scripts/audit/w6_r32_aiid_rule_rederive.py            # dry run: print affected ids
    python scripts/audit/w6_r32_aiid_rule_rederive.py --write    # rewrite ingest/aiid_full.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

import scrape_aiid  # noqa: E402

RETIRED = "AML.T0058"
PATH = ROOT / "ingest" / "aiid_full.json"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    emitters = [p for p, _l, _a, m, _v in scrape_aiid.TAXONOMY_RULES if RETIRED in m]
    if emitters:
        print(f"refusing: TAXONOMY_RULES still emit {RETIRED} via {emitters}; the re-derivation "
              "would not equal a re-ingest", file=sys.stderr)
        return 1
    raw = PATH.read_text(encoding="utf-8")
    rows = json.loads(raw)
    if json.dumps(rows, indent=2, ensure_ascii=False) != raw:
        print(f"refusing: {PATH.name} is not in ingest_aiid_snapshot's byte format", file=sys.stderr)
        return 2
    hit = []
    for r in rows:
        atlas = r.get("mitre_atlas") or []
        if RETIRED in atlas:
            r["mitre_atlas"] = [t for t in atlas if t != RETIRED]
            hit.append(r["source_id"])
    print(f"{len(hit)} row(s) carried {RETIRED}: {hit}")
    if a.write and hit:
        PATH.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8", newline="")
        print(f"rewrote {PATH.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
