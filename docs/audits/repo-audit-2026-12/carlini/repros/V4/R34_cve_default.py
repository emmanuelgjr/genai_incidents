"""R34: the CVE ingest default LLM04 + ASI04 (+ AML.T0010 via fill_taxonomy) on almost every CVE row.
Independent route: own class query on data; provenance check on the committed ingest JSON; the real
map_owasp_and_atlas() on a neutral description (fire-proof); seeded sample judged under two readings.
"""
import sys
from collections import Counter
import _v4lib as v

for ln, t in v.grep_line(v.ROOT / "scripts/ingest_cve_nvd_expanded.py", r'llm = \["LLM04"\]|asi = \["ASI04"\]'):
    print(f"code: scripts/ingest_cve_nvd_expanded.py:{ln}: {t.strip()}")
for ln, t in v.grep_line(v.ROOT / "scripts/merge_and_dedupe.py", r'"LLM04": \["AML.T0010"\]|"ASI04": \["AML.T0010"\]'):
    print(f"code: scripts/merge_and_dedupe.py:{ln}: {t.strip()}")

I = v.load()
cve = [r for r in I if v.src_class(r) == "cve"]
n = len(cve)
c = lambda lab, f: sum(1 for r in cve if lab in v.L(r, f))
sc = sum(1 for r in cve if r.get("attack_vector") == "supply-chain")
v.claim("R34", f"cve-class rows={n}; LLM04={c('LLM04','owasp_llm')} ASI04={c('ASI04','owasp_asi')} T0010={c('AML.T0010','mitre_atlas')}; attack_vector=supply-chain {sc}")
allr = lambda lab, f: sum(1 for r in I if lab in v.L(r, f))
print(f"  corpus-wide: LLM04 {allr('LLM04','owasp_llm')}, ASI04 {allr('ASI04','owasp_asi')}, T0010 {allr('AML.T0010','mitre_atlas')}")

sys.path.insert(0, str(v.ROOT / "scripts"))
from ingest_cve_nvd_expanded import map_owasp_and_atlas  # pure function
neutral = map_owasp_and_atlas("A cross-site scripting flaw in the admin page of a blog engine.", "xss")
other = map_owasp_and_atlas("Integer overflow in image parser.", "other")
v.claim("R34-fire", f"map_owasp_and_atlas(xss blog)={neutral}; (overflow,other)={other} -> LLM04/ASI04 emitted with no supply-chain signal")
# control: a row class where LLM04 is defensible -> attack_vector supply-chain rows
scr = [r for r in I if r.get("attack_vector") == "supply-chain"]
print(f"  control: supply-chain-vector rows {len(scr)}, carrying LLM04 {sum(1 for r in scr if 'LLM04' in v.L(r,'owasp_llm'))}")

S = v.sample(cve, 20, "R34")
for r in S:
    print(f"  {r['id']} {r.get('title','')[:90]!r} av={r.get('attack_vector')} llm={r.get('owasp_llm')} asi={r.get('owasp_asi')}")
    print(f"      desc: {r.get('description','')[:260]!r}")
try:
    from R34_judgements import J
except ImportError:
    J = {}
if J:
    assert set(J) == {r["id"] for r in S}
    for k, name in ((0, "LLM04 strict(first-party bug = wrong)"), (1, "ASI04 (no agentic supply chain = wrong)"), (2, "T0010 strict (no compromise = wrong)")):
        judged = [x for x in J.values() if x[k] != "na"]
        w = sum(1 for x in judged if x[k] == "W")
        v.claim("R34-sample", f"{name}: wrong {v.fmt_rate(w, len(judged))} seed={v.SEED}:R34")
