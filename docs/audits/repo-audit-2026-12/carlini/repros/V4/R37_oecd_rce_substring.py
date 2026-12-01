"""R37: OECD `rce` substring rule ('source', 'force', 'resources', ...) -> attack_vector rce + LLM10 + ASI05 (+T0050) + High.
Independent route: own regex over committed title + reference titles; the real map_taxonomy() on controls;
seeded sample of 20 judged by V4.
"""
import re, sys
from collections import Counter
import _v4lib as v

for ln, t in v.grep_line(v.ROOT / "scripts/ingest_oecd_aim.py", r'\("rce"|"exfil", "rce"|if kw in text'):
    print(f"code: scripts/ingest_oecd_aim.py:{ln}: {t.strip()}")
REAL = re.compile(r"\brce\b|remote code|code execution|ransomware|arbitrary code|malware", re.I)
INWORD = re.compile(r"[a-z]rce|rce[a-z]", re.I)

I = v.load()
oecd = [r for r in I if v.src_class(r) == "oecd"]
def text(r):
    return " ".join([r.get("title", "")] + [x.get("title", "") for x in v.L(r, "references") if isinstance(x, dict)])
rce = [r for r in oecd if r.get("attack_vector") == "rce"]
real = [r for r in rce if REAL.search(text(r))]
fake = [r for r in rce if not REAL.search(text(r))]
inword = [r for r in rce if INWORD.search(text(r))]
has = lambda rs, lab, f: sum(1 for r in rs if lab in v.L(r, f))
v.claim("R37", f"oecd-class rows={len(oecd)}; attack_vector=rce {len(rce)}; real code-exec term {len(real)}; no term {len(fake)} "
        f"(LLM10 {has(fake,'LLM10','owasp_llm')}, ASI05 {has(fake,'ASI05','owasp_asi')}, T0050 {has(fake,'AML.T0050','mitre_atlas')}); "
        f"severity {dict(Counter(r.get('severity') for r in fake))}; 'rce'-inside-a-word visible {len(inword)}")
other_asi05 = [r for r in oecd if r.get("attack_vector") != "rce" and "ASI05" in v.L(r, "owasp_asi") and not REAL.search(text(r))]
v.claim("R37", f"oecd rows with a non-rce vector, ASI05, no real term = {len(other_asi05)}; vectors {Counter(r.get('attack_vector') for r in other_asi05).most_common(5)}")

sys.path.insert(0, str(v.ROOT / "scripts"))
from ingest_oecd_aim import map_taxonomy
ctrl = {s: map_taxonomy(s) for s in ("nhtsa probes tesla crash, according to sources",
                                     "police force deploys camera", "ai model trained on scraped resources",
                                     "school bans chatbot")}
v.claim("R37-fire", "; ".join(f"{k!r}->{val}" for k, val in ctrl.items()))
# control class where the label is right: rows with a real term -> query flags 0 of them by construction; show them
v.show(real, ("attack_vector",))

S = v.sample(fake, 20, "R37")
v.show(S, ("attack_vector", "severity", "owasp_llm", "owasp_asi"))
try:
    from R37_judgements import J
except ImportError:
    J = {}
if J:
    assert set(J) == {r["id"] for r in S}
    w = sum(1 for x in J.values() if x[0] == "W")
    v.claim("R37-sample", f"attack_vector=rce wrong {v.fmt_rate(w, len(J))} seed={v.SEED}:R37")
