r"""R49 (V5): dated figures in live licence prose vs HEAD data.
For each figure: (1) extract it from the live file by regex (fails loudly if the text moved),
(2) recompute from data/ by a route of my own:
  OECD title-verbatim: per non-retracted entry with an OECD-AIM-* source id, title == the
      ingest title of one of those ids (ingest/oecd_aim_full_incidents.json) -- a title join,
      cross-checked against description_source == 'oecd-aim'.
  AIAAIC: content_license.source == 'aiaaic' (marker) and description_source == 'aiaaic' (sheet).
  OECD attribution: non-retracted entries with an OECD-AIM-* id, and how many carry a
      reference title containing 'AI Incidents and Hazards Monitor'.
  content_license: total and by source.
  AIID-linked union (tag aiid | aiid_id | AIID-* id | incidentdatabase.ai url) and marker count.
Fire-proof: each comparison prints STALE only when stated != computed; the extraction of the
SAME regex against a doctored copy of the text with the computed number substituted is run
in-process and must print OK.
"""
import json, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[6]
def rd(p): return (ROOT/p).read_text(encoding="utf-8")
J = json.loads(rd("data/incidents.json"))["incidents"]
NR = [e for e in J if e.get("status") != "retracted"]
ing = {r["source_id"]: r["title"] for r in json.loads(rd("ingest/oecd_aim_full_incidents.json"))}
oe = [e for e in NR if any(s.startswith("OECD-AIM-") for s in e["source_ids"])]
tv = [e for e in oe if any(e["title"] == ing.get(s) for s in e["source_ids"])]
ds = [e for e in NR if e.get("description_source") == "oecd-aim"]
attr = [e for e in oe if any("AI Incidents and Hazards Monitor" in (r.get("title") or "") for r in e["references"])]
cl = {}
for e in J:
    s = (e.get("content_license") or {}).get("source")
    if s: cl[s] = cl.get(s, 0) + 1
sheet = sum(1 for e in J if e.get("description_source") == "aiaaic")
def aiid(e):
    return ("aiid" in [t.lower() for t in e.get("tags") or []] or e.get("aiid_id") is not None
            or any(s.startswith("AIID-") for s in e["source_ids"])
            or any("incidentdatabase.ai" in (r.get("url") or "") for r in e["references"]))
au = [e for e in J if aiid(e)]
au_m = sum(1 for e in au if (e.get("content_license") or {}).get("source") == "aiid")
checks = [
 ("NOTICE-DATA", r"verbatim on ([\d,]+)\s+of ([\d,]+) non-retracted OECD", (len(tv), len(oe))),
 ("docs/SOURCE_LICENSES.md", r"reaching all ([\d,]+) AIAAIC-citing rows", (cl.get("aiaaic"),)),
 ("docs/SOURCE_LICENSES.md", r"\*\*([\d,]+) rows carry the field-level `content_license` marker", (sheet,)),
 ("docs/SOURCE_LICENSES.md", r"on every one of the ([\d,]+)/[\d,]+ OECD-AIM-sourced rows", (len(oe),)),
 ("docs/DATA_DICTIONARY.md", r"Present on ([\d,]+) rows as measured", (sum(cl.values()),)),
 ("NOTICE-DATA", r"definition of \"an AIID row\": 0 of ([\d,]+)", (len(au),)),
]
stale = 0
for f, rx, comp in checks:
    m = re.search(rx, rd(f))
    if not m: print(f"  MISSING-TEXT {f} /{rx}/"); continue
    st = tuple(int(x.replace(",", "")) for x in m.groups())
    ok = st == comp; stale += not ok
    print(f"  {'OK   ' if ok else 'STALE'} {f}: stated={st} computed={comp}")
    doctored = rd(f).replace(m.group(0), m.group(0).replace(m.group(1), f"{comp[0]:,}"))
    if len(comp) > 1: doctored = doctored.replace(m.group(0).replace(m.group(1), f"{comp[0]:,}"), m.group(0).replace(m.group(1), f"{comp[0]:,}").replace(m.group(2), f"{comp[1]:,}"))
    m2 = re.search(rx, doctored); st2 = tuple(int(x.replace(",", "")) for x in m2.groups())
    assert st2 == comp, ("fire-proof failed", st2, comp)
print(f"  cross-check: description_source=='oecd-aim' non-retracted={len(ds)}; OECD attribution on {len(attr)}/{len(oe)}; content_license by source={cl}; AIID union={len(au)} marked={au_m}")
dd = re.search(r"from (\w+) sources \(`content_license.source`\)", rd("docs/DATA_DICTIONARY.md"))
print(f"  DATA_DICTIONARY says '{dd.group(1)} sources'; data has {len(cl)}: {sorted(cl)}")
print(f"CLAIM R49 stale={stale}/{len(checks)} OECD_title={len(tv)}/{len(oe)} aiaaic_marker={cl.get('aiaaic')} aiaaic_sheet={sheet} oecd_rows={len(oe)} content_license={sum(cl.values())}({len(cl)} sources) aiid_union={len(au)}")
