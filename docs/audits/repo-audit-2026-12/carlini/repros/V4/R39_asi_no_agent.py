"""R39: OWASP ASI (Agentic Applications) codes on rows with no agentic signal.
Independent route: two proxies (the register's broad regex, and V4's own narrower one), sub-counts, the
scrape_aiid copilot|autopilot rule, and a seeded 20-row sample judged by V4 for (a) is there an agent at all,
(b) is any ASI code applicable. Definitional dependency: RU-02 ('no agent, no ASI').
"""
import re
from collections import Counter
import _v4lib as v

BROAD = re.compile(r"agent|agentic|mcp|tool-call|autonom|copilot|plugin|assistant", re.I)
NARROW = re.compile(r"\bagent(s|ic)?\b|\bmcp\b|tool[- ]call|function[- ]call|\bplugins?\b|\bauto-?gpt\b|\bcopilot\b|computer[- ]use|browser[- ]use", re.I)
I = v.load()
def txt(r):
    return " ".join([r.get("title", ""), r.get("description", ""), " ".join(map(str, v.L(r, "tags")))])
asi = [r for r in I if v.L(r, "owasp_asi")]
nb = [r for r in asi if not BROAD.search(txt(r))]
nn = [r for r in asi if not NARROW.search(txt(r))]
v.claim("R39", f"ASI-bearing rows={len(asi)}; no agentic signal: broad proxy {len(nb)}, narrow proxy {len(nn)}")
for code in ("ASI09", "ASI08", "ASI10"):
    rs = [r for r in I if code in v.L(r, "owasp_asi")]
    print(f"  {code}: {len(rs)} rows; deepfake {sum(1 for r in rs if r.get('attack_vector')=='deepfake')}; "
          f"'agent' in title {sum(1 for r in rs if re.search(r'agent', r.get('title',''), re.I))}; rce {sum(1 for r in rs if r.get('attack_vector')=='rce')}")
tes = [r for r in I if re.search(r"tesla|autopilot", r.get("title", ""), re.I) and re.search(r"autopilot", r.get("title", ""), re.I)]
print(f"  Autopilot-titled rows {len(tes)}; carry ASI01 {sum(1 for r in tes if 'ASI01' in v.L(r,'owasp_asi'))}")
for ln, t in v.grep_line(v.ROOT / "scripts/scrape_aiid.py", r"copilot|autopilot"):
    print(f"  code: scripts/scrape_aiid.py:{ln}: {t.strip()[:140]}")
# fire-proof: on rows where ASI is plausibly right (title says MCP/agent) the broad proxy flags 0 by construction;
mcp = [r for r in asi if re.search(r"\bmcp\b", r.get("title", ""), re.I)]
v.claim("R39-fire", f"title-MCP ASI rows {len(mcp)}, flagged by broad proxy {sum(1 for r in mcp if not BROAD.search(txt(r)))}")

S = v.sample(nb, 20, "R39")
v.show(S, ("attack_vector", "owasp_asi"))
try:
    from R39_judgements import J
except ImportError:
    J = {}
if J:
    assert set(J) == {r["id"] for r in S}
    na = sum(1 for x in J.values() if x[0] == "no-agent")
    w = sum(1 for x in J.values() if x[1] == "W")
    v.claim("R39-sample", f"proxy precision (truly no agent) {v.fmt_rate(na, len(J))}; ASI wrong (no-agent rule) {v.fmt_rate(w, len(J))} seed={v.SEED}:R39")
