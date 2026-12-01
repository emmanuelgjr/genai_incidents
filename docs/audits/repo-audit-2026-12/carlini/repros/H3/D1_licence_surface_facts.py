"""H3-D1 (class d): recompute factual sentences in NOTICE-DATA and docs/SOURCE_LICENSES.md that carry a number, a
date-bound code reference, or "never"/"always", from the tree at HEAD. Prints every check (true ones are the
controls), then the false ones. Excludes what R49, R50, R53, R57, R59 and N04 already cover (the 3,937/167,
1,517/1,422, 3,829, 3,767, 0-of-1,585 figures; summaries; D173 populations; terms ages; outreach; the raw blob).
"""
import ast
import json
import re
import _h3lib as h

R = h.ROOT
SL = (R / "docs/SOURCE_LICENSES.md").read_text(encoding="utf-8").splitlines()
ND = (R / "NOTICE-DATA").read_text(encoding="utf-8").splitlines()
def n(rel):
    x = json.loads((R / rel).read_text(encoding="utf-8"))
    return len(x if isinstance(x, list) else x["incidents"])
def has(lines, s):
    return [i + 1 for i, l in enumerate(lines) if s in l]

checks = []
def chk(cid, where, stated, observed, ok):
    checks.append((cid, where, stated, observed, ok))

chk("aiaaic-curated", f"SOURCE_LICENSES:{has(SL, '95 hand-curated rows')}", 95, n("ingest/aiaaic_incidents.json"), n("ingest/aiaaic_incidents.json") == 95)
chk("aiaaic-sheet-rows", f"SOURCE_LICENSES:{has(SL, 'filtered 1,504-row')}", "1,504-row ingest/aiaaic_sheet_incidents.json", n("ingest/aiaaic_sheet_incidents.json"), n("ingest/aiaaic_sheet_incidents.json") == 1504)
chk("research-rows", f"SOURCE_LICENSES:{has(SL, 'research_incidents.json`, 135 rows')}", 135, n("ingest/research_incidents.json"), n("ingest/research_incidents.json") == 135)
chk("vtr-rows", f"SOURCE_LICENSES:{has(SL, 'threat_reports_incidents.json`, 82 rows')}", 82, n("ingest/threat_reports_incidents.json"), n("ingest/threat_reports_incidents.json") == 82)
airi = n("ingest/airi_navigator_incidents.json")
chk("airi-rows", f"NOTICE-DATA:{has(ND, '1,457 AIRI Navigator rows')}", 1457, airi, airi == 1457)
aiid_rows = json.loads((R / "ingest/aiid_incidents.json").read_text(encoding="utf-8"))
aiid_rows = aiid_rows if isinstance(aiid_rows, list) else aiid_rows["incidents"]
k = sum(1 for r in aiid_rows if r["source_id"].startswith("AIID-"))
chk("aiid-curated", f"NOTICE-DATA:{has(ND, '63 hand-curated rows')}", "63 (AIID-id rows)", f"{k} AIID-id rows (+{len(aiid_rows)-k} EXT- rows in the same file)", k == 63)
af = h.J("ingest/aiid_full.json")
nt = [r["source_id"] for r in af if not re.match(r"^AI Incident Database \(AIID\) entry #\d+: ", r["description"])]
chk("aiid-always-template", f"SOURCE_LICENSES:{has(SL, 'is always an original templated sentence')}", "persisted description always templated", f"{len(nt)} non-template of {len(af)}", not nt)
nvd = h.grep_line("ingest_cve_nvd_expanded.py", r"first\[:177\] \+ \"\.\.\.\"|if len\(first\) > 180")
chk("nvd-title-177", f"NOTICE-DATA:{has(ND, 'first 177 characters')}", "177 + '...' when > 180", nvd, len(nvd) == 2)
d1500 = h.grep_line("ingest_cve_nvd_expanded.py", r'"description": description\[:1500\]')
chk("ghsa-1500", f"NOTICE-DATA:{has(ND, 'first 1,500 characters')}", 1500, d1500, len(d1500) >= 1)
mi = h.grep_line("ingest_hackingincidents.py", r"min_interval=3\.0")
chk("hiai-3s", f"SOURCE_LICENSES:{has(SL, '3 s host spacing')}", "3 s", mi, len(mi) == 1)
# the code-line citation in the OECD row
src = (R / "scripts/ingest_oecd_aim.py").read_text(encoding="utf-8")
fn = next(x for x in ast.parse(src).body if isinstance(x, ast.FunctionDef) and x.name == "classify_corpus_signal")
chk("oecd-lines", f"SOURCE_LICENSES:{has(SL, 'lines 188–209')}", "classify_corpus_signal() at scripts/ingest_oecd_aim.py lines 188-209",
    f"defined at :{fn.lineno}-{fn.end_lineno}; lines 188-209 hold: {src.splitlines()[187][:60].strip()!r} .. {src.splitlines()[208][:60].strip()!r}",
    188 <= fn.lineno <= 209)

for cid, where, stated, obs, ok in checks:
    print(f"  {'TRUE ' if ok else 'FALSE'} {cid:22} {where}: stated {stated!r}; observed {obs}")
false = [c for c in checks if not c[4]]
h.claim("H3-D1", f"{len(checks)} sentences recomputed, {len(false)} false at HEAD: " + "; ".join(f"{c[0]} @ {c[1]}" for c in false))
# fire-proof: the same comparison against a deliberately wrong stated value flips.
h.claim("H3-D1-fire", f"control: stating 82 for research_incidents.json would be {'TRUE' if n('ingest/research_incidents.json') == 82 else 'FALSE'}; stating 1,509 for the sheet would be {'TRUE' if n('ingest/aiaaic_sheet_incidents.json') == 1509 else 'FALSE'}")
