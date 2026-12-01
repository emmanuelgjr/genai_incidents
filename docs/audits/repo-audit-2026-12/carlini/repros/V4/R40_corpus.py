"""R40: corpus classifier falls through to `security`; estimated ~3,440 wrong (21.5%).
Independent route: V4's own seeded sample (n=30) from standing rows WITHOUT cve_ids (rows with cve_ids are
`security` by the classifier's first rule and are taken as correct); V4 judges each under the R1 reading
(security = exploit/vulnerability/deliberate misuse incl. fraud, deepfakes, CSAM, influence ops; else ai-harm).
"""
import re, sys
from collections import Counter
import _v4lib as v

for ln, t in v.grep_line(v.ROOT / "scripts/merge_and_dedupe.py", r'^def _classify_corpus|^    return "security"$|"exfil", "data breach", "data leak", "rce"'):
    print(f"code: scripts/merge_and_dedupe.py:{ln}: {t.strip()[:120]}")
I = v.load(standing_only=True)
nocve = [r for r in I if not v.L(r, "cve_ids")]
print("  standing", len(I), "corpus:", Counter(r.get("corpus") for r in I), "; no-cve rows", len(nocve), Counter(r.get("corpus") for r in nocve))
sys.path.insert(0, str(v.ROOT / "scripts"))
import merge_and_dedupe as m
fall = sum(1 for r in nocve if r.get("corpus") == "security" and not any(k in (r.get("title","")+" "+r.get("description","")+" "+" ".join(map(str,v.L(r,"tags")))).lower() for k in m._SECURITY_KEYWORDS_FOR_CORPUS))
v.claim("R40", f"no-cve standing rows labelled security with NO security keyword in title/desc/tags (pure fallthrough, by stored text) = {fall}")
v.claim("R40-fire", f"_classify_corpus(neutral harm text)={m._classify_corpus({'title':'hospital triage model under-prioritises elderly patients','description':'x','tags':[]})}; "
        f"with harm keyword={m._classify_corpus({'title':'hiring algorithm discriminates against women','description':'x','tags':[]})}; "
        f"'resource' substring={m._classify_corpus({'title':'school resource allocation algorithm discriminates','description':'x','tags':[]})}")
S = v.sample(nocve, 30, "R40")
v.show(S, ("corpus", "attack_vector"))
try:
    from R40_judgements import J
except ImportError:
    J = {}
if J:
    assert set(J) == {r["id"] for r in S}
    w = sum(1 for x in J.values() if x[0] == "W")
    lo, hi = v.wilson(w, len(J))
    N = len(nocve)
    v.claim("R40-sample", f"corpus wrong {v.fmt_rate(w, len(J))} on no-cve rows (N={N}) -> est {round(N*w/len(J))} rows "
            f"(range {round(N*lo)}-{round(N*hi)}); share of all standing {100*N*w/len(J)/len(I):.1f}% seed={v.SEED}:R40")
