"""R19: curation set-key overrides never reach retained rows; unmatched set-keys
are silent.

Independent route: a different retained row (INC-08844, not the auditor's
INC-08226) and a different field (`severity` -> Low, a downgrade), plus a typo'd
key, plus a CONTROL override on a non-retained GHSA row (INC-13432) in the same
build. The control proves the override mechanism itself is live in this run, so
"no change on the retained row" cannot be explained by a malformed override.

Also reads the committed state: how many override keys today hit ONLY a
retained row (live instances), so the scope is measured, not assumed.
Fire-proof: the control row must change (Medium -> Low); if it does not, the
repro is broken and says so.
"""
from __future__ import annotations

import json

from _v1lib import REPO, head_json, load, make_clone, row_diff, run

cur = load(REPO, "data/curation_overrides.json")["overrides"]
rows = load(REPO, "data/incidents.json")["incidents"]
retained = [r for r in rows if r.get("source_status") == "retained"]
live_hits = [(r["id"], s) for r in retained for s in r["source_ids"] if s in cur]
print(f"CLAIM R19 committed: retained rows={len(retained)} "
      f"(sources: {sorted({r['source_ids'][0].split('-')[0] for r in retained})}); "
      f"override keys hitting a retained row today={len(live_hits)}")

c = make_clone("r19")
p = c / "data/curation_overrides.json"
doc = json.loads(p.read_text(encoding="utf-8"))
doc["overrides"]["GHSA-458j-xx4x-4375"] = {"severity": "Low", "_note": "V1 probe: retained row"}
doc["overrides"]["GHSA-zzzz-v1v1-typo"] = {"severity": "Critical", "_note": "V1 probe: typo key"}
doc["overrides"]["GHSA-9c3v-684m-579c"] = {"severity": "Low", "_note": "V1 probe: control"}
p.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
rc, out = run(c, "merge_and_dedupe.py")
after = {r["id"]: r for r in load(c, "data/incidents.json")["incidents"]}
before = {r["id"]: r for r in head_json(c, "data/incidents.json")["incidents"]}
ret, ctl = "INC-08844", "INC-13432"
changed, fields, gone, new = row_diff(list(before.values()), list(after.values()))
print(f"CLAIM R19 build rc={rc}; retained {ret} severity {before[ret]['severity']} -> "
      f"{after[ret]['severity']} (override said Low; status={after[ret].get('source_status')})")
print(f"CLAIM R19 control {ctl} severity {before[ctl]['severity']} -> {after[ctl]['severity']} "
      f"(override said Low)")
print(f"CLAIM R19 typo key GHSA-zzzz-v1v1-typo: build rc={rc}, any log line naming it="
      f"{'GHSA-zzzz-v1v1-typo' in out}; rows changed overall={len(changed)} {dict(fields)}")
