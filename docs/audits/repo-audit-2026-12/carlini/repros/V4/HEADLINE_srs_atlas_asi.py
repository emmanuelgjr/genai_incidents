"""Register headline figures 'ATLAS sample error 84%, ASI 79%' (02 §2.1, n=62, stratified, UNWEIGHTED, [A]).
Independent route: a SIMPLE random sample of 25 standing rows (so the rate is a population estimate without
weights), judged by V4 for 'any mitre_atlas technique inapplicable' and 'any owasp_asi code inapplicable'.
Rows with the field empty are 'na' and leave that denominator.
"""
import _v4lib as v

I = v.load(standing_only=True)
S = v.sample(I, 25, "HEADLINE")
for r in S:
    print(f"  {r['id']} [{v.src_class(r)}] {r.get('title','')[:95]!r} av={r.get('attack_vector')}\n      atlas={r.get('mitre_atlas')} asi={r.get('owasp_asi')}")
try:
    from HEADLINE_judgements import J
except ImportError:
    J = {}
if J:
    assert set(J) == {r["id"] for r in S}
    for k, name in ((0, "mitre_atlas"), (1, "owasp_asi")):
        jd = [x for x in J.values() if x[k] != "na"]
        w = sum(1 for x in jd if x[k] == "W")
        v.claim("HEADLINE", f"{name} any-wrong {v.fmt_rate(w, len(jd))} (SRS of standing rows) seed={v.SEED}:HEADLINE")
if J:
    jd = [x for x in J.values() if x[0] != "na"]
    w2 = sum(1 for x in jd if x[0] == "W" and not x[2])
    v.claim("HEADLINE", f"mitre_atlas any-wrong if AML.T0010 were accepted (RU-03 b): {v.fmt_rate(w2, len(jd))}")
