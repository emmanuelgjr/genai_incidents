r"""R53 (V5): licence populations with no SOURCE_LICENSES row.
Independent route (the 75-row D169 figure is [A]; I measure what I can define from data):
 (a) curated CVE: shipped rows whose description equals (whitespace-normalised) a description
     in ingest/cve_incidents.json; how many carry content_license; whether SOURCE_LICENSES /
     NOTICE-DATA / dep5 name that file.
 (b) AVID: shipped rows with an AVID-* source id; marked (content_license.source=='avid') vs
     unmarked; unmarked split by whether the shipped description equals an
     ingest/avid_owasp_incidents.json (curated) description.
Fire-proof: the same "file named on surface" test for avid_owasp_incidents.json (which IS named)
must print >0, and the description-join applied to wave12_avid.json rows marked 'avid' must
find marked rows (>0).
"""
import json, re, pathlib, collections
ROOT = pathlib.Path(__file__).resolve().parents[6]
def rd(p): return (ROOT/p).read_text(encoding="utf-8")
def n(s): return re.sub(r"\s+", " ", s or "").strip()
def load(f):
    d = json.loads(rd("ingest/" + f)); return d["incidents"] if isinstance(d, dict) else d
J = [e for e in json.loads(rd("data/incidents.json"))["incidents"] if e.get("status") != "retracted"]
surf = {s: rd(s) for s in ("docs/SOURCE_LICENSES.md", "NOTICE-DATA", ".reuse/dep5")}
for f in ("cve_incidents.json", "avid_owasp_incidents.json"):
    print(f"  {f} named on: {[s for s, t in surf.items() if f in t]}")
cd = {n(r["description"]) for r in load("cve_incidents.json")}
cv = [e for e in J if n(e["description"]) in cd]
print(f"  (a) rows with curated-CVE description: {len(cv)}; with content_license: {sum(1 for e in cv if e.get('content_license'))}; by description_source: {collections.Counter(e.get('description_source') for e in cv)}")
ad = {n(r["description"]) for r in load("avid_owasp_incidents.json")}
wd = {n(r["description"]) for r in load("wave12_avid.json")}
av = [e for e in J if any(s.startswith("AVID-") for s in e["source_ids"])]
mk = [e for e in av if (e.get("content_license") or {}).get("source") == "avid"]
um = [e for e in av if e not in mk]
um_cur = [e for e in um if n(e["description"]) in ad]
print(f"  (b) AVID-sourced rows={len(av)} marked={len(mk)} unmarked={len(um)} unmarked_with_curated_desc={len(um_cur)}; control marked rows with wave12 desc={sum(1 for e in mk if n(e['description']) in wd)}")
cur_all = [e for e in J if n(e["description"]) in ad]
print(f"  rows (any source id) with curated-AVID description: {len(cur_all)}; marked={sum(1 for e in cur_all if e.get('content_license'))}")
print(f"CLAIM R53 curated_cve_desc_rows={len(cv)} unmarked={sum(1 for e in cv if not e.get('content_license'))} cve_incidents_named={any('cve_incidents.json' in t for t in surf.values())} avid_rows={len(av)} avid_marked={len(mk)} curated_avid_desc_rows={len(cur_all)} unmarked={sum(1 for e in cur_all if not e.get('content_license'))}")
