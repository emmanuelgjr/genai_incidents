"""R06: the published-ID contract has no machine guard.

Independent route (not the auditor's exec-hook mutation):
  (a) call validate.check_integrity in-process on the committed corpus, then on
      in-memory variants: one row's id duplicated; one published row removed.
      Compare against MY OWN ledger check (ids in the last release tag must be
      live or have a deprecation `from`), which is the control that must fire.
  (b) in a scratch clone, truncate data/id_deprecations.json, run the merge
      step and validate.py, and count the records left.

Fire-proof: the ledger check prints 0 missing on the committed corpus and 1 on
the row-removed variant; the duplicate-id detector prints 0 on the corpus and 1
on the variant. validate's verdict is printed next to each, so a validate that
DID guard the contract would show non-empty problems on the variants.
Usage: python R06_id_contract.py [--no-build]
"""
from __future__ import annotations

import copy
import sys

from _v1lib import REPO, load, make_clone, run, tag_json

sys.path.insert(0, str(REPO / "scripts"))
import validate  # noqa: E402

data = load(REPO, "data/incidents.json")
deps = load(REPO, "data/id_deprecations.json")["deprecations"]
tag = load(REPO, "data/last_release.json")["tag"]


_ALL = None


def all_release_ids():
    """Union of ids over EVERY release tag (v*), not only the last one: an id
    retired before the last release is still a published citation."""
    global _ALL
    if _ALL is None:
        import subprocess
        tags = subprocess.run(["git", "tag", "-l", "v*"], cwd=REPO, capture_output=True,
                              text=True, check=True).stdout.split()
        _ALL = set()
        for t in tags:
            try:
                j = tag_json(REPO, t, "data/incidents.json")
            except Exception:
                continue
            rows = j["incidents"] if isinstance(j, dict) else j
            _ALL |= {r.get("id") for r in rows if r.get("id")}
    return _ALL


def ledger_missing(d, dep, last_only=False):
    rel = ({r["id"] for r in tag_json(REPO, tag, "data/incidents.json")["incidents"]}
           if last_only else all_release_ids())
    live = {r["id"] for r in d["incidents"]}
    froms = {x["from"] for x in dep}
    return sorted(rel - live - froms)


def dup_ids(d):
    from collections import Counter
    return [i for i, n in Counter(r["id"] for r in d["incidents"]).items() if n > 1]


p0 = validate.check_integrity(data, deps)
print(f"CLAIM R06 ledger universe: {len(all_release_ids())} distinct ids across all release tags")
print(f"CLAIM R06 control: committed corpus validate problems={len(p0)} "
      f"ledger_missing={len(ledger_missing(data, deps))} dup_ids={len(dup_ids(data))}")

dup = copy.deepcopy(data)
dup["incidents"][1]["id"] = dup["incidents"][0]["id"]
# The real failure would also leave the old id dangling; keep keys unique so only
# the id contract is under test.
p1 = validate.check_integrity(dup, deps)
print(f"CLAIM R06 dup-id variant: validate problems={len(p1)} "
      f"(id-related={sum('id' in x and 'cve_ids' not in x and 'source_ids' not in x for x in p1)}) "
      f"independent dup_ids={len(dup_ids(dup))} ledger_missing={len(ledger_missing(dup, deps))}")

victim = "INC-08880"
drop = copy.deepcopy(data)
drop["incidents"] = [r for r in drop["incidents"] if r["id"] != victim]
p2 = validate.check_integrity(drop, deps)
print(f"CLAIM R06 drop-{victim} variant: validate problems={len(p2)} "
      f"independent ledger_missing={ledger_missing(drop, deps)}")

if "--no-build" not in sys.argv:
    c = make_clone("r06_dep")
    p = c / "data" / "id_deprecations.json"
    before = len(load(c, "data/id_deprecations.json")["deprecations"])
    raw = p.read_bytes()
    p.write_bytes(raw[: len(raw) // 2])  # truncated mid-record: not parseable
    rc, out = run(c, "merge_and_dedupe.py")
    try:
        after = len(load(c, "data/id_deprecations.json")["deprecations"])
    except Exception as exc:  # file still corrupt => build refused to rewrite
        after = f"unparseable({type(exc).__name__})"
    vrc, vout = run(c, "validate.py")
    print(f"CLAIM R06 truncated-deprecations: build rc={rc} records {before} -> {after}; "
          f"validate rc={vrc}")
    # Independent: how many tag ids are now neither live nor tombstoned?
    import json
    d2 = json.loads((c / "data/incidents.json").read_text(encoding="utf-8"))
    dp2 = json.loads((c / "data/id_deprecations.json").read_text(encoding="utf-8"))["deprecations"]
    print(f"CLAIM R06 truncated-deprecations: ids published in ANY release tag now neither live "
          f"nor tombstoned={len(ledger_missing(d2, dp2))} (last tag only: "
          f"{len(ledger_missing(d2, dp2, last_only=True))}); live rows={len(d2['incidents'])}")
