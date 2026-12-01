r"""R47 (V5): docs/index.html says "Every entry is cross-mapped to four core taxonomies" and
"Curated index". Independent route: extract the sentences from the HTML, then count standing
rows (status not retracted/unverified; reproduces stats incident_count) with an empty list in
any of owasp_llm, owasp_asi, nist_ai_rmf, mitre_atlas; and quality_tier == 'curated'.
Fire-proof: the same "every" test applied to a field that IS universal ('id') must report 0
missing; incident_count from data must equal our standing count.
"""
import json, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[6]
html = (ROOT/"docs/index.html").read_text(encoding="utf-8")
claim = re.search(r"Every entry is cross-mapped to four core taxonomies", html)
cur = re.search(r"Curated index of publicly disclosed", html)
J = json.loads((ROOT/"data/incidents.json").read_text(encoding="utf-8"))
D = [e for e in J["incidents"] if e.get("status") not in ("retracted", "unverified")]
F = ("owasp_llm", "owasp_asi", "nist_ai_rmf", "mitre_atlas")
miss_any = sum(1 for e in D if any(not e.get(f) for f in F))
miss_all = sum(1 for e in D if all(not e.get(f) for f in F))
curated = sum(1 for e in D if e.get("quality_tier") == "curated")
ctl = sum(1 for e in D if not e.get("id"))
print(f"  html claim present: every={bool(claim)} curated={bool(cur)}; standing={len(D)} incident_count={J['incident_count']}; control missing id={ctl}")
print(f"CLAIM R47 standing={len(D)} lacking>=1 core taxonomy={miss_any} lacking all four={miss_all} quality_tier_curated={curated}")
