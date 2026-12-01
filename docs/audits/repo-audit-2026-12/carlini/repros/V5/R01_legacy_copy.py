r"""R01 (V5): how much shipped `description` text is copied from legacy/.

Independent route (not 03 §5 check 1): direction is DESCRIPTION -> LEGACY. For every shipped
entry, tokenise `description` (lowercase, \w+ tokens) into word 8-grams and measure the fraction
present in the 8-gram set of each legacy file's text (md: Impact Summary table cells; json:
every string value). A row is
  EXACT   if its whitespace-normalised description equals a legacy cell/string,
  NEAR    if containment >= 0.80 (and not exact),
  PARTIAL if 0.30 <= containment < 0.80.
Rows with < 8 tokens are skipped (reported). Fire-proof: --control runs the same metric with the
legacy corpus replaced by a shuffled-word version of itself (expect 0 EXACT/NEAR) and with a
description known to be copied (INC-01370) and one rewritten under D97 (INC-02646).
Usage: python R01_legacy_copy.py [--control]
"""
import json, re, sys, random, pathlib, collections
ROOT = pathlib.Path(__file__).resolve().parents[6]
N = 8
def toks(s): return re.findall(r"\w+", s.lower())
def grams(t): return {tuple(t[i:i+N]) for i in range(len(t)-N+1)}
def norm(s): return re.sub(r"\s+", " ", s).strip()

def md_cells(p):
    cells = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.startswith("|**"):
            parts = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(parts) >= 3: cells.append(norm(parts[2]))
    return cells
def json_strings(o, out):
    if isinstance(o, str): out.append(norm(o))
    elif isinstance(o, dict): [json_strings(v, out) for v in o.values()]
    elif isinstance(o, list): [json_strings(v, out) for v in o]
    return out

leg = {
 "ASI_md": md_cells(ROOT/"legacy/ASI_Agentic_Exploits_Incidents.md"),
 "additional_md": md_cells(ROOT/"legacy/additional-exploits-incidents.md"),
 "legacy_json": json_strings(json.loads((ROOT/"legacy/incidents.json").read_text(encoding="utf-8")), []),
}
control = "--control" in sys.argv
if control:
    rng = random.Random(1234)
    for k, v in leg.items():
        w = " ".join(v).split(); rng.shuffle(w); leg[k] = [" ".join(w)]
G = {k: set().union(*[grams(toks(c)) for c in v]) for k, v in leg.items()}
EX = {k: set(v) for k, v in leg.items()}

D = json.loads((ROOT/"data/incidents.json").read_text(encoding="utf-8"))["incidents"]
res = collections.defaultdict(list); short = 0
for e in D:
    d = e.get("description") or ""
    t = toks(d); g = grams(t)
    if not g: short += 1; continue
    best = max(G, key=lambda k: len(g & G[k]))
    c = len(g & G[best]) / len(g)
    nd = norm(d)
    exact = next((k for k in EX if nd in EX[k]), None)
    if exact: res[("EXACT", exact)].append(e["id"])
    elif c >= 0.80: res[("NEAR", best)].append(e["id"])
    elif c >= 0.30: res[("PARTIAL", best)].append(e["id"])
leg_src = {e["id"] for e in D if any(s.startswith(("LEGACY-INC-", "INC-")) for s in e.get("source_ids") or [])}
tot = {k: sum(len(v) for (kk, _), v in res.items() if kk == k) for k in ("EXACT", "NEAR", "PARTIAL")}
print(f"entries={len(D)} skipped_short={short} control={control}")
for k in sorted(res): print(f"  {k[0]:8s} {k[1]:14s} {len(res[k]):4d}  e.g. {res[k][:4]}")
hit = set().union(*res.values()) if res else set()
eq = {x for (kk, _), v in res.items() if kk in ("EXACT", "NEAR") for x in v}
print(f"  EXACT+NEAR rows without a LEGACY-/INC- source id: {len(eq - leg_src)} {sorted(eq - leg_src)[:6]}")
st = {e["id"]: e.get("source_status") for e in D}
print(f"  EXACT+NEAR by source_status: {collections.Counter(st[x] for x in eq)}")
Gmd = G["ASI_md"] | G["additional_md"]
jx = [x for (kk, src), v in res.items() if kk == "EXACT" and src == "legacy_json" for x in v]
byid = {e["id"]: e for e in D}
def cmd(i):
    g = grams(toks(byid[i]["description"])); return len(g & Gmd) / len(g) if g else 0.0
j80 = [i for i in jx if cmd(i) >= 0.80]; j30 = [i for i in jx if 0.30 <= cmd(i) < 0.80]
print(f"  json-exact rows whose text is ALSO tracker-md text: >=0.80 containment {len(j80)} {j80[:5]}; 0.30-0.80 {len(j30)}")
for probe in ("INC-01370", "INC-02646"):
    e = next(x for x in D if x["id"] == probe); g = grams(toks(e["description"]))
    print(f"  probe {probe}: max containment {max(len(g & G[k]) / len(g) for k in G):.2f}")
print(f"CLAIM R01 exact={tot['EXACT']} near(>=0.80)={tot['NEAR']} partial(0.30-0.80)={tot['PARTIAL']} "
      f"md_exact_or_near={sum(len(v) for (kk,s),v in res.items() if kk in ('EXACT','NEAR') and s.endswith('_md'))} "
      f"json_exact_or_near={sum(len(v) for (kk,s),v in res.items() if kk in ('EXACT','NEAR') and s=='legacy_json')} "
      f"json_rows_also_tracker_text(>=0.80)={len(j80) if not control else 0}")
