r"""R54 (V5): the OECD AIM `title` (LLM output per NOTICE-DATA) ships verbatim, and twice per row.
Independent route: join each non-retracted shipped row's OECD-AIM-* source ids to the ingest
title in ingest/oecd_aim_full_incidents.json; count rows whose `title` equals it, and rows where
ANY references[].title also equals it (the "twice"). Also confirm the upstream-is-LLM statement
is what NOTICE-DATA itself says (o3-mini). Fire-proof: the same join for AIID rows against the
OECD ingest must give 0.
"""
import json, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[6]
def rd(p): return (ROOT/p).read_text(encoding="utf-8")
ing = {r["source_id"]: r["title"] for r in json.loads(rd("ingest/oecd_aim_full_incidents.json"))}
J = [e for e in json.loads(rd("data/incidents.json"))["incidents"] if e.get("status") != "retracted"]
def otitles(e): return {ing[s] for s in e["source_ids"] if s in ing}
oe = [e for e in J if otitles(e)]
t = [e for e in oe if e["title"] in otitles(e)]
twice = [e for e in t if any((r.get("title") or "") in otitles(e) for r in e["references"])]
r0 = [e for e in t if e["references"] and e["references"][0].get("title") in otitles(e)]
ctl = [e for e in J if e.get("aiid_id") is not None and not otitles(e) and e["title"] in set(ing.values())]
print(f"  NOTICE-DATA names o3-mini: {'o3-mini' in rd('NOTICE-DATA')}; control AIID-only rows with an OECD title: {len(ctl)}")
ing_twice = sum(1 for r in json.loads(rd("ingest/oecd_aim_full_incidents.json")) if r.get("references") and r["references"][0].get("title") == r["title"])
print(f"  rows with the title also in a reference: {[e['id'] for e in twice]}; ingest snapshot rows with references[0].title == title: {ing_twice}")
print(f"CLAIM R54 oecd_rows={len(oe)} title_verbatim={len(t)} also_in_a_reference_title={len(twice)} in_references0={len(r0)}")
