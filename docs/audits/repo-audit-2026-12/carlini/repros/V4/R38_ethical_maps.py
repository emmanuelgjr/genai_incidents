"""R38: AIRI / AIAAIC ethical-issue maps put OWASP/ATLAS codes on harm rows; union-only merge spreads them.
Independent route: data query on final rows + join to the committed AIAAIC ingest (aiaaic_ethical_tags) to
attribute LLM08/LLM03 to the Transparency/Accountability cells; seeded 20-row sample of the 905 judged.
"""
import json
from collections import Counter
import _v4lib as v

for p, rx in (("scripts/ingest_aiaaic_sheet.py", r'"(Transparency|Accountability|Safety)": \['),
              ("scripts/ingest_airi_navigator.py", r'"(1\.1|7\.1|7\.3)": \(')):
    for ln, t in v.grep_line(v.ROOT / p, rx):
        print(f"code: {p}:{ln}: {t.strip()}")
I = v.load()
oth = [r for r in I if r.get("attack_vector") == "other" and "LLM10" in v.L(r, "owasp_llm") and "AML.T0050" in v.L(r, "mitre_atlas")]
v.claim("R38", f"attack_vector=other & LLM10 & T0050: {len(oth)}; by class {Counter(v.src_class(r) for r in oth).most_common()}")
airi = sum(1 for r in oth if any(str(s).startswith(("AIRI", "VTR-")) or "airi" in json.dumps(v.L(r, "references")).lower() for s in v.L(r, "source_ids")))
print(f"  of which carry an AIRI reference/id: {airi}")

raw = json.loads((v.ROOT / "ingest/aiaaic_sheet_incidents.json").read_text(encoding="utf-8"))
raw = raw if isinstance(raw, list) else raw["incidents"]
tags = {x["source_id"]: [t.lower() for t in (x.get("aiaaic_ethical_tags") or [])] for x in raw}
aia = [r for r in I if any(s in tags for s in v.L(r, "source_ids"))]
def tagged(r, t):
    return any(t in tags.get(s, []) for s in v.L(r, "source_ids"))
tr = [r for r in aia if tagged(r, "transparency")]
ac = [r for r in aia if tagged(r, "accountability")]
v.claim("R38", f"AIAAIC-sheet rows in data={len(aia)}; Transparency-tagged {len(tr)} of which carry LLM08 {sum(1 for r in tr if 'LLM08' in v.L(r,'owasp_llm'))}; "
        f"Accountability-tagged {len(ac)} carry LLM03 {sum(1 for r in ac if 'LLM03' in v.L(r,'owasp_llm'))}")
# fire-proof: LLM08 on AIAAIC rows WITHOUT the Transparency tag -> if the cell is the cause this should be ~0
ntr = [r for r in aia if not tagged(r, "transparency")]
v.claim("R38-fire", f"AIAAIC rows without Transparency tag carrying LLM08: {sum(1 for r in ntr if 'LLM08' in v.L(r,'owasp_llm'))}/{len(ntr)}; "
        f"without Accountability tag carrying LLM03: {sum(1 for r in aia if not tagged(r,'accountability') and 'LLM03' in v.L(r,'owasp_llm'))}")

S = v.sample(oth, 20, "R38")
v.show(S, ("owasp_llm", "owasp_asi"))
try:
    from R38_judgements import J
except ImportError:
    J = {}
if J:
    assert set(J) == {r["id"] for r in S}
    w = sum(1 for x in J.values() if x[0] == "W")
    v.claim("R38-sample", f"LLM10+T0050 wrong on attack_vector=other rows: {v.fmt_rate(w, len(J))} seed={v.SEED}:R38")
