"""H3-A6 (class a, severity path): ingest_external.ingest_atlas() sets severity Critical when the case-study summary
contains any of ["critical", "ransomware", "rce", "remote code execution", "$1 billion", "millions of"] as a BARE
substring. "rce" matches "source", "resources", "enforcement". ingest/atlas_full.json is still loaded by the merge
(it is an ingest/*.json file), and merge_into takes the max severity, so the Critical survives. Same mechanism as
R37's OECD severity branch and D155's AIID fix, in a file neither covered (D155 fixed scrape_aiid only).
"""
import re
import _h3lib as h

for i, t in h.grep_line("ingest_external.py", r'"ransomware", "rce"'):
    print(f"code: scripts/ingest_external.py:{i}: {t}")
WB = chr(92) + "b"
A = h.J("ingest/atlas_full.json")
S = h.by_source_id(h.shipped())
OTHER = ["critical", "ransomware", "remote code execution", "$1 billion", "millions of"]
only = []
for r in A:
    s = r["description"].lower()
    if r["severity"] == "Critical" and "rce" in s and not re.search(WB + "rce" + WB, s) and not any(k in s for k in OTHER):
        only.append(r)
crit = sum(1 for r in A if r["severity"] == "Critical")
rows = [(r, x) for r in only for x in S.get(r["source_id"], [])]
single = [(r, x) for r, x in rows if len(x["source_ids"]) == 1]
h.claim("H3-A6", f"atlas_full.json: {crit} Critical of {len(A)}; {len(only)} are Critical ONLY because 'rce' occurs inside a word: "
        + ", ".join(f"{r['source_id']}[{', '.join(sorted(set(m.group(0) for m in re.finditer(r'[a-z]*rce[a-z]*', r['description'].lower()))))}]" for r in only))
h.claim("H3-A6", f"shipped: {len(rows)} rows all Critical={all(x['severity']=='Critical' for _, x in rows)}; single-source (severity attributable to this rule alone): "
        + ", ".join(f"{x['id']} {x['title'][:50]!r}" for _, x in single))
JD = {"INC-07190": ("W", "GPT-2 model replication by researchers (CS0007); no harm event that would warrant Critical; trigger is 'source'")}
assert sorted(JD) == sorted(x["id"] for _, x in single)
h.judge_report("H3-A6", JD, len(single))
ATL = lambda s: "Critical" if any(k in s.lower() for k in ["critical", "ransomware", "rce", "remote code execution", "$1 billion", "millions of"]) else "High"
h.claim("H3-A6-fire", f"committed list on 'researchers replicated the open-source model' -> {ATL('researchers replicated the open-source model')}; control 'researchers replicated the model' -> {ATL('researchers replicated the model')}")
