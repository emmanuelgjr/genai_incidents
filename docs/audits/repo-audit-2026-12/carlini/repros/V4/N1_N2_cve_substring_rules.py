"""NEW N1/N2 (V4 hunt): two more substring rules in ingest_cve_nvd_expanded.map_owasp_and_atlas (also used by
ingest_cvelistv5.py:240), not in the register:
  N1  "credential"|"api key"|"secret"|"token leak" anywhere in the description -> ASI03 (Identity & Privilege Abuse)
  N2  "training data"|"data poisoning"|"dataset" anywhere -> LLM05 (Data and Model Poisoning) + ASI04 + AML.T0020
Independent route: trigger regex over committed CVE-class descriptions vs stored labels (attribution both ways),
the real function on controls (fire-proof), seeded samples judged by V4.
"""
import re, sys
from collections import Counter
import _v4lib as v

P = v.ROOT / "scripts/ingest_cve_nvd_expanded.py"
for ln, t in v.grep_line(P, r'"credential" in d|"training data" in d|atlas.append\("AML.T0020"\)'):
    print(f"code: scripts/ingest_cve_nvd_expanded.py:{ln}: {t.strip()}")
I = v.load()
C = [r for r in I if v.src_class(r) == "cve"]
d = lambda r: (r.get("description") or "").lower()
T1 = lambda r: any(k in d(r) for k in ("credential", "api key", "secret", "token leak"))
T2 = lambda r: any(k in d(r) for k in ("training data", "data poisoning", "dataset"))
has = lambda r, lab, f: lab in v.L(r, f)

t1 = [r for r in C if T1(r)]
a3 = [r for r in C if has(r, "ASI03", "owasp_asi")]
v.claim("N1", f"CVE rows with trigger term {len(t1)}, of which ASI03 {sum(1 for r in t1 if has(r,'ASI03','owasp_asi'))}; CVE rows with ASI03 {len(a3)}: "
        f"trigger present {sum(1 for r in a3 if T1(r))}, vector auth-bypass {sum(1 for r in a3 if r.get('attack_vector')=='auth-bypass')}, neither {sum(1 for r in a3 if not T1(r) and r.get('attack_vector')!='auth-bypass')}")
only_secret = [r for r in t1 if "secret" in d(r) and not any(k in d(r) for k in ("credential", "api key", "token leak"))]
print(f"  triggered by 'secret' alone: {len(only_secret)}")
t2 = [r for r in C if T2(r)]
l5 = [r for r in C if has(r, "LLM05", "owasp_llm")]
v.claim("N2", f"CVE rows with trigger term {len(t2)}, of which LLM05 {sum(1 for r in t2 if has(r,'LLM05','owasp_llm'))} / T0020 {sum(1 for r in t2 if has(r,'AML.T0020','mitre_atlas'))}; "
        f"CVE rows with LLM05 {len(l5)}: trigger present {sum(1 for r in l5 if T2(r))}; vector model-poisoning/backdoor among them {sum(1 for r in l5 if r.get('attack_vector') in ('model-poisoning','backdoor'))}")
print("  trigger split:", Counter(next(k for k in ("training data", "data poisoning", "dataset") if k in d(r)) for r in t2))
sys.path.insert(0, str(v.ROOT / "scripts"))
from ingest_cve_nvd_expanded import map_owasp_and_atlas as f
v.claim("N-fire", f"f('Verifiable Secret Sharing library crashes', dos)={f('Verifiable Secret Sharing library crashes','dos')}; "
        f"f('XSS in dataset viewer page', xss)={f('XSS in dataset viewer page','xss')}; control f('XSS in viewer page', xss)={f('XSS in viewer page','xss')}")

pop1 = [r for r in t1 if has(r, "ASI03", "owasp_asi") and r.get("attack_vector") != "auth-bypass"]
v.claim("N1", f"sampling population (trigger & ASI03 & vector != auth-bypass) = {len(pop1)}; N2 population (trigger & LLM05) = {sum(1 for r in t2 if has(r,'LLM05','owasp_llm'))}")
S1 = v.sample([r for r in t1 if has(r, "ASI03", "owasp_asi") and r.get("attack_vector") != "auth-bypass"], 15, "N1")
S2 = v.sample([r for r in t2 if has(r, "LLM05", "owasp_llm")], 15, "N2")
for name, S in (("N1", S1), ("N2", S2)):
    print(f"--- {name} sample")
    for r in S:
        m = re.search(r".{0,70}(credential|api key|secret|token leak|training data|data poisoning|dataset).{0,70}", d(r))
        print(f"  {r['id']} {r.get('title','')[:80]!r} av={r.get('attack_vector')}\n      ...{m.group(0) if m else ''}...")
try:
    from N1_N2_judgements import J1, J2
except ImportError:
    J1 = J2 = {}
for name, S, J, lab in (("N1", S1, J1, "ASI03"), ("N2", S2, J2, "LLM05+T0020")):
    if J:
        assert set(J) == {r["id"] for r in S}, name
        w = sum(1 for x in J.values() if x[0] == "W")
        v.claim(f"{name}-sample", f"{lab} wrong {v.fmt_rate(w, len(J))} seed={v.SEED}:{name}")
