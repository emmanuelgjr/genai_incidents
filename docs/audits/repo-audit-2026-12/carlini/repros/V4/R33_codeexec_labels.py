"""R33: code-execution labels (ASI05, AML.T0050, LLM10) on attack vectors that do not execute code.
Own vector partition (stated): CODE = rce, command-injection, deserialization, sandbox-escape, malware, ransomware.
sql-injection reported separately (it injects into a query interpreter; contestable either way).
"""
from collections import Counter
import _v4lib as v

CODE = {"rce", "command-injection", "deserialization", "sandbox-escape", "malware", "ransomware"}
I = v.load()
for p, rx in (("scripts/ingest_cve_nvd_expanded.py", r'attack_vector (==|in) .*(ssrf|xss|sql-injection)'),
              ("scripts/merge_and_dedupe.py", r'"rce": \["LLM10"\], "xss"|"LLM10": \["AML.T0050"\]'),
              ("scripts/merge_and_dedupe.py", r'"ASI05": \["AML.T0050"\]')):
    for ln, t in v.grep_line(v.ROOT / p, rx):
        print(f"code: {p}:{ln}: {t.strip()}")

def non_code(r, incl_sqli=False):
    av = r.get("attack_vector")
    return av not in CODE and (incl_sqli or av != "sql-injection")

for lab, fld in (("AML.T0050", "mitre_atlas"), ("ASI05", "owasp_asi"), ("LLM10", "owasp_llm")):
    have = [r for r in I if lab in v.L(r, fld)]
    nc = [r for r in have if non_code(r)]
    nc2 = [r for r in have if non_code(r, True)]
    v.claim("R33", f"{lab}: on {len(have)} rows; non-code-exec vector {len(nc)} (excl sqli) / {len(nc2)} (sqli counted non-code)")
    print("   top vectors:", Counter(r.get("attack_vector") for r in nc2).most_common(7))
    print("   by class   :", Counter(v.src_class(r) for r in nc2).most_common(6))

# fire-proof: the same query on the code-exec class must be 0 by construction, and on a class where the
# label is genuinely right (rce rows) we show the share that carries it.
rce = [r for r in I if r.get("attack_vector") == "command-injection"]
v.claim("R33-fire", f"query on command-injection rows (label correct class) flags {sum(1 for r in rce if non_code(r))}; "
        f"{sum(1 for r in rce if 'ASI05' in v.L(r,'owasp_asi'))}/{len(rce)} of them carry ASI05")

pop = [r for r in I if "ASI05" in v.L(r, "owasp_asi") and non_code(r, True)]
S = v.sample(pop, 20, "R33")
v.show(S, ("attack_vector", "owasp_asi", "owasp_llm"))
try:
    from R33_judgements import J
except ImportError:
    J = {}
if J:
    assert set(J) == {r["id"] for r in S}
    w = sum(1 for x in J.values() if x[0] == "W")
    v.claim("R33-sample", f"ASI05 wrong on non-code-exec rows: {v.fmt_rate(w, len(J))} seed={v.SEED}:R33")
