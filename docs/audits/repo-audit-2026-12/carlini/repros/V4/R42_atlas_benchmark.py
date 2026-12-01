"""R42: ATLAS case-study rows carry heuristic codes, not MITRE's; 20 case studies not ingested; stale second path.
Independent route: own YAML parse of the pinned ingest/atlas/ATLAS-2026.10.yaml (pyyaml), own scorer, two
scoring populations (per-row union gold, and only rows with exactly one case study), own naive baselines
(top-3 by gold frequency AND a non-tuned 'T0051 everywhere'), and a perfect-prediction control (fire-proof).
"""
import json, re, subprocess
from collections import Counter
import yaml
import _v4lib as v

Y = yaml.safe_load((v.ROOT / "ingest/atlas/ATLAS-2026.10.yaml").read_text(encoding="utf-8"))
cs_ids = sorted(Y["case-studies"].keys())
gold_all = {}
for cs, rel in (Y.get("relationships") or {}).items():
    if not cs.startswith("AML.CS"):
        continue
    gold_all[cs] = {e["target"] for e in (rel.get("employs") or []) if str(e.get("target", "")).startswith("AML.T")}
links = sum(len(s) for s in gold_all.values())
I = v.load()
rows = []
for r in I:
    css = sorted({m.group(0) for s in v.L(r, "source_ids") for m in [re.search(r"AML\.CS\d{4}", str(s))] if m})
    if css:
        rows.append((r, css))
in_corpus = sorted({c for _, cs in rows for c in cs})
missing = [c for c in cs_ids if c not in in_corpus]
v.claim("R42", f"pinned YAML case studies={len(cs_ids)} (gold technique links {links}); corpus rows carrying a case-study id={len(rows)} "
        f"covering {len(in_corpus)}; missing {len(missing)} ({missing[0] if missing else ''}..{missing[-1] if missing else ''})")
raw = json.loads((v.ROOT / "ingest/atlas_full.json").read_text(encoding="utf-8"))
raw = raw if isinstance(raw, list) else raw["incidents"]
print(f"  ingest/atlas_full.json: {len(raw)} case studies, non-empty mitre_atlas on {sum(1 for x in raw if x.get('mitre_atlas'))}")

def score(pred_fn, pop):
    tp = fp = fn = 0
    for r, css in pop:
        g = set().union(*(gold_all.get(c, set()) for c in css))
        p = set(pred_fn(r))
        tp += len(p & g); fp += len(p - g); fn += len(g - p)
    P = tp / (tp + fp) if tp + fp else 0.0
    R = tp / (tp + fn) if tp + fn else 0.0
    F = 2 * P * R / (P + R) if P + R else 0.0
    return dict(tp=tp, fp=fp, fn=fn, P=round(P, 3), R=round(R, 3), F1=round(F, 3))

repo = lambda r: v.L(r, "mitre_atlas")
freq = Counter(t for _, css in rows for c in css for t in gold_all.get(c, set()))
top3 = [t for t, _ in freq.most_common(3)]
single = [(r, c) for r, c in rows if len(c) == 1]
v.claim("R42", f"repo exact-ID all rows {score(repo, rows)}")
v.claim("R42", f"repo exact-ID single-CS rows only (n={len(single)}) {score(repo, single)}")
v.claim("R42", f"naive top3 {top3} {score(lambda r: top3, rows)}; untuned constant ['AML.T0051'] {score(lambda r: ['AML.T0051'], rows)}")
extra_rows = sum(1 for r, css in rows if set(repo(r)) - set().union(*(gold_all.get(c, set()) for c in css)))
extra_codes = sum(len(set(repo(r)) - set().union(*(gold_all.get(c, set()) for c in css))) for r, css in rows)
v.claim("R42", f"rows carrying >=1 technique MITRE does not list: {extra_rows}/{len(rows)}; extra technique codes {extra_codes}")
gold_pred = lambda r: set().union(*(gold_all.get(c, set()) for c in [m.group(0) for s in v.L(r, 'source_ids') for m in [re.search(r'AML\.CS\d{4}', str(s))] if m]))
v.claim("R42-fire", f"perfect prediction control {score(gold_pred, rows)} ; empty prediction {score(lambda r: [], rows)}")
for ln, t in v.grep_line(v.ROOT / "README.md", r"all case studies parsed"):
    print(f"  doc: README.md:{ln}: {t.strip()[:120]}")
log = subprocess.run(["git", "-C", str(v.ROOT), "log", "-1", "--format=%h %ad", "--date=short", "--", "ingest/atlas_full.json"], capture_output=True, text=True).stdout.strip()
print(f"  ingest/atlas_full.json last commit: {log}; writer: scripts/ingest_external.py:194")
gold_tac = {}
for cs, rel in (Y.get("relationships") or {}).items():
    if cs.startswith("AML.CS"):
        gold_tac[cs] = {e.get("tactic") for e in (rel.get("employs") or []) if e.get("tactic")}
xt = sum(len(set(v.L(r, "mitre_atlas_tactics")) - set().union(*(gold_tac.get(c, set()) for c in css))) for r, css in rows)
v.claim("R42", f"extra tactic codes (row tactics not among the case studies' employs tactics) {xt}")
