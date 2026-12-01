"""R08: corrupt/truncated human-curation inputs are swallowed; build rc 0.

Independent route: a different truncation than the auditor's (`printf '{"overrides": {'`):
I cut each file at 50% of its bytes, run the real merge step in a scratch
clone, and diff every row against HEAD's committed data/incidents.json
(per-row, per-field), plus validate.py's rc.

Control / fire-proof: the same driver with the file left intact (`--control`)
must show rc 0 and 0 changed rows; a fail-closed loader would show rc != 0 and
an unchanged incidents.json on the truncated runs.
Usage: python R08_corrupt_curation_inputs.py [curation|capec|freshness|control]...
"""
from __future__ import annotations

import sys

from _v1lib import head_json, load, make_clone, row_diff, run

TARGETS = {
    "curation": "data/curation_overrides.json",
    "capec": "mappings/cwe_capec.json",
    "freshness": "data/source_freshness.json",
    "issue88": "data/issue88_remediation.json",
    "control": None,
}

for name in (sys.argv[1:] or ["control", "curation", "capec"]):
    rel = TARGETS[name]
    c = make_clone(f"r08_{name}")
    if rel:
        p = c / rel
        raw = p.read_bytes()
        p.write_bytes(raw[: len(raw) // 2])
    rc, out = run(c, "merge_and_dedupe.py")
    before = head_json(c, "data/incidents.json")["incidents"]
    after = load(c, "data/incidents.json")["incidents"]
    changed, fields, gone, new = row_diff(before, after)
    stamped = sum(1 for r in after if r["id"] in set(changed) and r.get("updated") != next(
        (b.get("updated") for b in before if b["id"] == r["id"]), None))
    capec_lost = sum(1 for b in before if b.get("capec_ids")) - sum(1 for a in after if a.get("capec_ids"))
    vrc, _ = run(c, "validate.py")
    applied = "[curation] applied" in out
    print(f"CLAIM R08 {name}: build rc={rc} validate rc={vrc} rows_changed={len(changed)} "
          f"updated_restamped={stamped} ids_gone={len(gone)} ids_new={len(new)} "
          f"capec_rows_lost={capec_lost} curation_log_line={'yes' if applied else 'no'} "
          f"top_fields={fields.most_common(8)}")
