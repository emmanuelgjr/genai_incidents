r"""R71 (V5): are the OWASP LLM 2026 mapping-file descriptions still OWASP's own text?
Independent route: fetch the canonical upstream markdown named in the mapping file
(GenAI-Security-Project/GenAI-LLM-Top10 2026/final/LLMxx_*.md) through read-only `gh api`,
and per entry measure the fraction of the mapping `description` word 8-grams found in the
upstream page (c8). VERBATIM if c8 >= 0.5. Also check the 2025->2026 crosswalk for prose
fields. Fire-proof: the same metric with each description compared to a DIFFERENT entry's
upstream page (rotated) must be ~0; a description compared to its own upstream page with
word order reversed must drop to ~0.
"""
import json, re, subprocess, pathlib, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parents[6]
def toks(s): return re.findall(r"\w+", s.lower())
def g8(t): return {tuple(t[i:i+8]) for i in range(len(t)-7)}
def gh(path):
    return subprocess.run(["gh", "api", path, "-H", "Accept: application/vnd.github.raw"], capture_output=True, text=True, encoding="utf-8").stdout
m = json.loads((ROOT/"mappings/owasp_llm_top10_2026.json").read_text(encoding="utf-8"))["entries"]
lst = json.loads(subprocess.run(["gh", "api", "repos/GenAI-Security-Project/GenAI-LLM-Top10/contents/2026/final"], capture_output=True, text=True).stdout)
pages = {}
for f in lst:
    mm = re.match(r"(LLM\d\d)_", f["name"])
    if mm: pages[mm.group(1)] = gh(f"repos/GenAI-Security-Project/GenAI-LLM-Top10/contents/2026/final/{f['name']}")
codes = sorted(m); res = []
for i, c in enumerate(codes):
    d = " ".join(str(v) for k, v in m[c].items() if k in ("description", "scope") and isinstance(v, str))
    g = g8(toks(d)); up = g8(toks(pages.get(c, "")))
    other = g8(toks(pages.get(codes[(i+1) % len(codes)], "")))
    rev = g8(list(reversed(toks(pages.get(c, "")))))
    c8 = len(g & up)/len(g) if g else 0
    res.append((c, round(c8, 2), round(len(g & other)/len(g), 2) if g else 0, round(len(g & rev)/len(g), 2) if g else 0, len(toks(d))))
for r in res: print(f"  {r[0]} c8={r[1]} rotated={r[2]} reversed={r[3]} words={r[4]}")
cw = json.loads((ROOT/"mappings/owasp_llm_2025_to_2026.json").read_text(encoding="utf-8"))["crosswalk"]
prose = sum(1 for v in cw.values() for k, x in v.items() if isinstance(x, str) and len(x.split()) > 8)
print(f"  crosswalk prose fields (>8 words): {prose}")
print(f"CLAIM R71 entries={len(res)} verbatim(c8>=0.5)={sum(1 for r in res if r[1] >= 0.5)} any_8word_verbatim_span={sum(1 for r in res if r[1] > 0)} median_c8={sorted(r[1] for r in res)[len(res)//2]} max_control={max(max(r[2], r[3]) for r in res)}")
