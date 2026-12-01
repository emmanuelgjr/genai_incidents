r"""R45 (V5): README says garak/promptfoo give "one entry per probe"/"one entry per plugin".
Independent route: count shipped entries per GARAK-*/PROMPTFOO-* source id (not source_count),
i.e. how many distinct entries the source ids land in. One-entry-per-probe holds iff
entries == distinct source ids. Fire-proof: the same ratio for ATLAS-* ids (case studies are
documented as one entry each) is printed as a control.
"""
import json, re, pathlib, collections
ROOT = pathlib.Path(__file__).resolve().parents[6]
D = json.loads((ROOT/"data/incidents.json").read_text(encoding="utf-8"))["incidents"]
readme = (ROOT/"README.md").read_text(encoding="utf-8")
for pat in ("one entry per LLM vulnerability scanner probe", "one entry per red-team plugin"):
    print(f"  README contains {pat!r}: {pat in readme}")
def stat(prefix):
    ids = collections.defaultdict(set)
    for e in D:
        for s in e.get("source_ids") or []:
            if s.upper().startswith(prefix): ids[s].add(e["id"])
    ents = set().union(*ids.values()) if ids else set()
    return len(ids), len(ents), sorted(ents)[:3]
out = {p: stat(p) for p in ("GARAK-", "PROMPTFOO-", "AML.CS", "ATLAS-")}
for p, v in out.items(): print(f"  {p:11s} distinct_source_ids={v[0]} entries={v[1]} e.g. {v[2]}")
print(f"CLAIM R45 garak {out['GARAK-'][0]} probes -> {out['GARAK-'][1]} entries; promptfoo {out['PROMPTFOO-'][0]} plugins -> {out['PROMPTFOO-'][1]} entries")
