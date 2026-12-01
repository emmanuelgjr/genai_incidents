"""R41: severity. (a) missing severity -> 'Medium' indistinguishable from a real Medium; (b) merge keeps the max;
(c) CVSS-scored rows outside their own band; (d) Critical counts.
Independent route: own band function (v3 and v2 bands both applied, chosen by the stored vector's version);
the real _normalise_severity() on controls; real merge_into() on a synthetic pair (fire-proof of max-on-merge).
"""
import sys
from collections import Counter
import _v4lib as v

for ln, t in v.grep_line(v.ROOT / "scripts/merge_and_dedupe.py", r'^def _normalise_severity|return "Medium"|# Pick higher severity|or "Medium"'):
    print(f"code: scripts/merge_and_dedupe.py:{ln}: {t.strip()}")
ORD = {"Low": 0, "Medium": 1, "High": 2, "Critical": 3}
def band3(s):
    return "Critical" if s >= 9 else "High" if s >= 7 else "Medium" if s >= 4 else "Low" if s > 0 else None
def band2(s):  # NVD CVSS v2 qualitative: Low 0-3.9, Medium 4-6.9, High 7-10 (no Critical)
    return "High" if s >= 7 else "Medium" if s >= 4 else "Low"
I = v.load()
ST = [r for r in I if r.get("status") not in v.NOT_STANDING]
nocvss = [r for r in I if r.get("cvss_score") is None]
cv = [r for r in I if r.get("cvss_score") is not None]
med = [r for r in nocvss if r.get("severity") == "Medium"]
v.claim("R41", f"(a) non-CVSS rows {len(nocvss)}, severity Medium {len(med)}; by class {Counter(v.src_class(r) for r in med).most_common(4)}")
def ver(r):
    vec = r.get("cvss_vector") or ""
    return "4" if vec.startswith("CVSS:4") else "3" if vec.startswith("CVSS:3") else "2" if vec and not vec.startswith("CVSS:") else "?"
out3 = [r for r in cv if band3(float(r["cvss_score"])) and r.get("severity") != band3(float(r["cvss_score"]))]
above = [r for r in out3 if ORD[r["severity"]] > ORD[band3(float(r["cvss_score"]))]]
print("  out-of-v3-band by vector version:", Counter(ver(r) for r in out3))
out_vs = [r for r in out3 if not (ver(r) == "2" and r.get("severity") == band2(float(r["cvss_score"])))]
v.claim("R41", f"(c) CVSS rows {len(cv)}; outside v3 band {len(out3)} (above {len(above)}); after allowing v2 band on v2-vector rows {len(out_vs)}; "
        f"multi-source among out-of-band {sum(1 for r in out3 if len(v.L(r,'source_ids'))>1)}")
single = [r for r in out3 if len(v.L(r, "source_ids")) == 1]
v.claim("R41", f"(c2) single-source out-of-band rows {len(single)} -> max-on-merge cannot explain these; the label already disagrees "
        f"with the score at ingest (ingest_cve_nvd_expanded.py:481 takes the source's baseSeverity label, :823 GHSA's own label)")
crit = [r for r in ST if r.get("severity") == "Critical"]
v.claim("R41", f"(d) standing Critical {len(crit)}, without CVSS {sum(1 for r in crit if r.get('cvss_score') is None)}")

sys.path.insert(0, str(v.ROOT / "scripts"))
import merge_and_dedupe as m
ctl = {repr(x): m._normalise_severity(x) for x in (None, "", "bogus", "medium", "Low")}
t = {"severity": "Low", "source_ids": ["A"], "references": [], "title": "t", "description": "d"}
s = {"severity": "High", "source_ids": ["B"], "references": [], "title": "t", "description": "d"}
try:
    m.merge_into(t, s); merged = t["severity"]
except Exception as e:  # merge_into may need more keys; report rather than hide
    merged = f"merge_into raised {type(e).__name__}: {e}"
t2 = {"severity": "Low", "source_ids": ["A"], "references": [], "title": "t", "description": "d"}
s2 = {"severity": m._normalise_severity(None), "source_ids": ["B"], "references": [], "title": "t", "description": "d"}
try:
    m.merge_into(t2, s2); merged2 = t2["severity"]
except Exception as e:
    merged2 = f"raised {type(e).__name__}"
v.claim("R41-fire", f"_normalise_severity {ctl}; merge_into(Low<-High)={merged}; merge_into(real Low <- missing normalised at :1020)={merged2} (normalize_entry runs before merge, so a missing value outranks a real Low)")
print("  sample of out-of-band rows (seeded):")
for r in v.sample(out3, 12, "R41"):
    print(f"   {r['id']} score={r['cvss_score']} vec={str(r.get('cvss_vector'))[:22]} sev={r['severity']} v3band={band3(float(r['cvss_score']))} srcs={len(v.L(r,'source_ids'))} {r.get('title','')[:60]!r}")
