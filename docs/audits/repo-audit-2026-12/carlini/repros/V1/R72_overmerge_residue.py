"""R72: known over-merge and dedupe residue named on the board.

The register row is board testimony ([A]). Independent route: for every named id,
read the committed row and the ingest rows behind its source_ids (my own
source_id -> ingest title index), and print what would make it an over-merge
(members whose own titles share no content word with each other) or a duplicate
pair (two live rows, shared reference URL keys / near-identical titles). Also
recompute the Wilson interval behind "about 1-24 residual duplicates" from the
board's own n=40, k=1, scaled to the ledger population (HIAI- rows).

Fire-proof: the over-merge signal prints `distinct member titles` per id; a
single-incident row (control INC-07566, one AIID member) prints 1. The duplicate
check prints shared URL keys; an unrelated control pair prints 0.
"""
from __future__ import annotations

import math
import re
import sys
from collections import defaultdict

from _v1lib import REPO, load

sys.path.insert(0, str(REPO / "scripts"))
import merge_and_dedupe as m  # noqa: E402

rows = {r["id"]: r for r in load(REPO, "data/incidents.json")["incidents"]}
deps = {d["from"]: d for d in load(REPO, "data/id_deprecations.json")["deprecations"]}

titles = defaultdict(set)
for p in sorted((REPO / "ingest").glob("*.json")):
    if m._is_ingest_side_file(p):
        continue
    raw = load(REPO, f"ingest/{p.name}")
    if isinstance(raw, dict):
        raw = next((raw[k] for k in ("incidents", "entries", "data") if k in raw), [])
    for r in raw:
        if not isinstance(r, dict):
            continue
        sids = ([r["source_id"]] if r.get("source_id") else []) + list(r.get("source_ids") or [])
        for s in sids:
            s = re.sub(r"^AIID-(\d+)-OECD$", r"AIID-\1", s)
            if r.get("title"):
                titles[s].add(m.title_key(r["title"]))


def describe(i):
    if i not in rows:
        d = deps.get(i)
        return f"{i}: NOT LIVE (deprecation: {d and {k: d[k] for k in ('into', 'reason')}})"
    r = rows[i]
    fams = sorted({re.sub(r"[-_]?\d.*$", "", s) for s in r["source_ids"]})
    mt = set()
    for s in r["source_ids"]:
        mt |= titles.get(s, set())
    return (f"{i}: live, {len(r['source_ids'])} source_ids, families={fams}, distinct member titles={len(mt)}, "
            f"title={r['title'][:60]!r}")


for i in ["INC-07566", "INC-08177", "INC-02320", "INC-02999", "INC-02680", "INC-08183", "INC-08450",
          "INC-02646", "INC-02454", "INC-02774", "INC-04179", "INC-04142", "INC-04067"]:
    print("CLAIM R72 " + describe(i))
r83 = rows.get("INC-08183")
if r83:
    print(f"CLAIM R72 INC-08183 carries AIID-898={'AIID-898' in r83['source_ids']}; "
          f"AIID-898 member titles={sorted(titles.get('AIID-898', set()))[:2]}")


def urlkeys(r):
    return {m.normalize_url(x.get("url", "")) for x in r.get("references") or []} - {""}


for a, b in [("INC-03248", "INC-01349"), ("INC-02850", "INC-10278"), ("INC-07566", "INC-01349")]:
    if a in rows and b in rows:
        sh = urlkeys(rows[a]) & urlkeys(rows[b])
        print(f"CLAIM R72 pair {a}/{b}: both live; shared reference URL keys={len(sh)}; titles="
              f"{rows[a]['title'][:50]!r} | {rows[b]['title'][:50]!r}")
    else:
        print(f"CLAIM R72 pair {a}/{b}: live={a in rows},{b in rows}")


def wilson(k, n, z=1.959964):
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return c - h, c + h


lo, hi = wilson(1, 40)
hiai = sum(1 for r in rows.values() if any(s.startswith("HIAI-") for s in r["source_ids"]))
print(f"CLAIM R72 Wilson(1/40)={lo:.3%}..{hi:.3%}; x HIAI-sourced rows ({hiai}) = {lo*hiai:.1f}..{hi*hiai:.1f}")
