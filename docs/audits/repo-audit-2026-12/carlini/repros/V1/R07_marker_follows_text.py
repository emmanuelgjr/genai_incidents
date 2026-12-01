"""R07 (second route): does the content_license marker follow the licensed TEXT?

The register says merge_into "drops" the marker. Independent check of what the
drop would cost: (1) per row at HEAD, cross-tab description_source (who wrote the
shipped text) against content_license.source; a licensed text without its marker
is the breach shape. (2) Which fields merge_into can move from an absorbed row
into the survivor (read from its source with ast, not from the auditor's list),
and whether any licensed ingest file carries one of those as text.
Fire-proof: the same cross-tab on an in-memory copy with ONE marker popped from a
cvelistv5-text row must report 1 mismatch.
"""
from __future__ import annotations

import ast
import copy
import json
from collections import Counter

from _v1lib import REPO, load

LIC = {"aiaaic": "aiaaic", "cvelistv5": "cve", "cve-cna-via-avid": "cve", "hackingincidents": "hackingincidents"}


def mismatches(rows):
    bad = []
    for r in rows:
        want = LIC.get(r.get("description_source"))
        got = (r.get("content_license") or {}).get("source")
        if want and want != got:
            bad.append(r["id"])
    return bad


rows = load(REPO, "data/incidents.json")["incidents"]
tab = Counter((r.get("description_source"), (r.get("content_license") or {}).get("source")) for r in rows)
print(f"CLAIM R07 HEAD licensed-text rows missing their marker={len(mismatches(rows))}; crosstab="
      f"{dict(tab.most_common())}")
mut = copy.deepcopy(rows)
victim = next(r for r in mut if r.get("description_source") == "cvelistv5")
victim.pop("content_license")
print(f"CLAIM R07 fire-proof: one marker popped ({victim['id']}) -> mismatches={len(mismatches(mut))}")

src = (REPO / "scripts/merge_and_dedupe.py").read_text(encoding="utf-8")
fn = next(n for n in ast.parse(src).body if isinstance(n, ast.FunctionDef) and n.name == "merge_into")
moved = set()
for node in ast.walk(fn):
    if isinstance(node, ast.For) and isinstance(node.iter, ast.Tuple):
        moved |= {e.value for e in node.iter.elts if isinstance(e, ast.Constant)}
    if isinstance(node, ast.Subscript) and isinstance(node.ctx, ast.Store) and isinstance(node.slice, ast.Constant):
        moved.add(node.slice.value)
print(f"CLAIM R07 fields merge_into writes on the survivor={sorted(moved)}; title/description among them="
      f"{bool({'title', 'description'} & moved)}")
carried = {}
for f in ("aiaaic_incidents.json", "aiaaic_sheet_incidents.json", "wave12_cvelistv5.json",
          "wave13_hackingincidents.json", "wave12_avid.json"):
    d = json.loads((REPO / "ingest" / f).read_text(encoding="utf-8"))
    carried[f] = sorted({k for r in d for k in r} & {"impact", "mitigations"})
print(f"CLAIM R07 licensed ingest files carrying a free-text field merge_into moves (impact/mitigations)={carried}")
