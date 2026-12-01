"""H3-B1 (class b): severity contradicts the row's OWN cvss_vector on rows that carry a vector but no cvss_score.
R41/N7 measured severity vs cvss_score on the 6,885 scored rows; rows whose score was dropped (R07's merge_into
mechanism) are outside that population. Route: own CVSS v3.x base-score implementation (_h3lib.cvss3_base),
validated here against every scored row's own cvss_score (calibration), then applied to vector-only rows.
"""
from collections import Counter
import _h3lib as h

I = h.shipped()
# calibration: our calculator vs the shipped cvss_score on rows that have both
both = [r for r in I if r.get("cvss_score") is not None and str(r.get("cvss_vector") or "").startswith("CVSS:3")]
agree = sum(1 for r in both if h.cvss3_base(r["cvss_vector"]) == float(r["cvss_score"]))
h.claim("H3-B1-calib", f"own CVSS3 calculator equals shipped cvss_score on {agree}/{len(both)} rows having both")

vo = [r for r in I if r.get("cvss_vector") and r.get("cvss_score") is None]
v3 = [r for r in vo if str(r["cvss_vector"]).startswith("CVSS:3")]
bad = []
for r in v3:
    s = h.cvss3_base(r["cvss_vector"])
    if s is None:
        continue
    if h.band(s) != r["severity"]:
        bad.append((r, s))
above = sum(1 for r, s in bad if ["None", "Low", "Medium", "High", "Critical"].index(r["severity"]) > ["None", "Low", "Medium", "High", "Critical"].index(h.band(s)))
h.claim("H3-B1", f"vector-but-no-score rows {len(vo)} (v3 {len(v3)}, v4 {len(vo)-len(v3)}); severity outside the band of the row's own v3 vector: {len(bad)}/{len(v3)} ({above} above, {len(bad)-above} below)")
print("  by (shipped severity -> vector band):", Counter((r['severity'], h.band(s)) for r, s in bad).most_common())
for r, s in sorted(bad, key=lambda x: x[0]["id"]):
    print(f"    {r['id']} severity={r['severity']} vector_base={s} ({h.band(s)}) {r['cvss_vector']} src={r['source_ids'][:3]}")
# fire-proof: a control row whose severity matches its vector is NOT flagged, and a mutated copy is.
ctl = next(r for r, in [(x,) for x in v3] if h.band(h.cvss3_base(r["cvss_vector"])) == r["severity"])
mut = dict(ctl, severity="Low" if ctl["severity"] != "Low" else "Critical")
f = lambda r: h.band(h.cvss3_base(r["cvss_vector"])) != r["severity"]
h.claim("H3-B1-fire", f"control {ctl['id']} ({ctl['severity']}, base {h.cvss3_base(ctl['cvss_vector'])}) flagged={f(ctl)}; same row with severity={mut['severity']} flagged={f(mut)}")

# stratification: a row with several CVE/GHSA ids may legitimately take a higher severity from another advisory,
# so the strict contradiction is the single-advisory row; "Low" on a 0.0 vector is reported apart (schema has no None).
import re as _re
def n_adv(r):
    return sum(1 for s in r["source_ids"] if _re.match(r"^(CVE|GHSA)-", s))
single = [(r, s) for r, s in bad if n_adv(r) == 1]
soft = [(r, s) for r, s in single if s == 0.0 and r["severity"] == "Low"]
hard = [(r, s) for r, s in single if not (s == 0.0 and r["severity"] == "Low")]
h.claim("H3-B1-strict", f"single-advisory rows among the {len(bad)}: {len(single)}; of these {len(soft)} are Low on a 0.0 vector (soft), {len(hard)} are a hard contradiction: " + ", ".join(f"{r['id']}={r['severity']}@{s}" for r, s in hard))
