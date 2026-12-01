"""R20: keyless rows get a new INC id on every build; legacy rows bypass
normalize_entry.

Independent route: (1) unit: normalize_entry on a keyless raw row returns a row
(not None) with source_ids == []. (2) scratch clone: one ingest file with TWO
rows, a keyless probe and a CONTROL that carries a source_id; build three times;
print each build's id for both. (3) committed corpus: count of rows with no
key today, and count of legacy rows (the bypass population), derived from the
legacy file and the output, not from the build log.
Fire-proof: the control row must keep one id across builds; if the keyless row
also kept one id, the claim is refuted.
"""
from __future__ import annotations

import json
import sys

from _v1lib import REPO, load, make_clone, run

sys.path.insert(0, str(REPO / "scripts"))
import merge_and_dedupe as m  # noqa: E402

base = {"title": "V1 probe keyless incident about an LLM agent",
        "description": "A synthetic probe row used only in a scratch clone for the V1 audit.",
        "year": 2026, "date": "2026-11-01",
        "references": [{"url": "https://example.invalid/v1/keyless", "title": "probe"}]}
n = m.normalize_entry(dict(base))
print(f"CLAIM R20 unit: normalize_entry(keyless) is None={n is None}; "
      f"source_ids={n and n.get('source_ids')} cve_ids={n and n.get('cve_ids')}")

rows = load(REPO, "data/incidents.json")["incidents"]
keyless_now = [r["id"] for r in rows if not (r.get("source_ids") or r.get("cve_ids"))]
c = make_clone("r20")  # parse_existing.py has regenerated the gitignored legacy file here
leg = json.loads((c / "data/legacy_consolidated.json").read_text(encoding="utf-8"))["incidents"]
leg_n = len(leg)
leg_keyless = sum(1 for r in leg if not (r.get("source_ids") or r.get("cve_ids")))
legacy_out = sum(1 for r in rows if any(s.startswith(("LEGACY-", "INC-")) for s in r.get("source_ids") or []))
print(f"CLAIM R20 committed: rows with no source_id and no CVE={len(keyless_now)}; "
      f"legacy_consolidated rows={leg_n} (of which keyless before the LEGACY- stamp={leg_keyless}); output rows carrying a LEGACY-/INC- source id={legacy_out}")

ctl = dict(base, title="V1 probe keyed control incident about an LLM agent", source_id="V1PROBE-0001",
           references=[{"url": "https://example.invalid/v1/keyed", "title": "probe"}])
(c / "ingest/zz_v1_probe.json").write_text(json.dumps([base, ctl], indent=1), encoding="utf-8")
seen = []
for i in range(3):
    rc, out = run(c, "merge_and_dedupe.py")
    out_rows = load(c, "data/incidents.json")["incidents"]
    k = [r["id"] for r in out_rows if r["title"] == base["title"]]
    kc = [r["id"] for r in out_rows if r["title"] == ctl["title"]]
    dep = load(c, "data/id_deprecations.json")["deprecations"]
    tomb = [d for d in dep if d["from"] in {x for s in seen for x in s[1]}]
    seen.append((rc, k, kc))
    print(f"CLAIM R20 build{i+1}: rc={rc} keyless_ids={k} control_ids={kc} "
          f"tombstones_for_earlier_keyless_ids={len(tomb)}")
vrc, vout = run(c, "validate.py")
print(f"CLAIM R20 validate after 3 builds: rc={vrc}")
