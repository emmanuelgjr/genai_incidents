r"""R58 (V5): do shipped titles come from OSV `summary`?
Offline route. In ingest/cve_nvd_expanded.json the OSV phase either ADDS a new record whose
title is OSV `summary` (scripts/ingest_cve_nvd_expanded.py osv_to_record: "title": summary) or
MERGES into an existing NVD/GHSA record, adding only refs + the 'osv' tag (title untouched).
The snapshot does not persist which phase created a record, so the measurement is a bound:
  UPPER: shipped titles equal to the title of any 'osv'-tagged ingest record (OSV saw it).
  LOWER: shipped titles equal to the title of an 'osv'-tagged record with NO 'nvd' and NO
         'ghsa' tag (only the OSV phase can have created it).
  PREFIX: osv_id prefixes persisted (PYSEC-/GO-/MAL-/OSV-) on records that keep the key.
Fire-proof: self-join of the ingest rows must be 100%; reversed-title join must be 0.
"""
import json, re, ast, pathlib, collections
ROOT = pathlib.Path(__file__).resolve().parents[6]
def rd(p): return (ROOT/p).read_text(encoding="utf-8")
def tg(r):
    t = r.get("tags") or []
    return set(ast.literal_eval(t)) if isinstance(t, str) else set(t)
ing = json.loads(rd("ingest/cve_nvd_expanded.json")); ing = ing["incidents"] if isinstance(ing, dict) else ing
osv = [r for r in ing if "osv" in tg(r)]
osv_only = [r for r in osv if not tg(r) & {"nvd", "ghsa"}]
J = [e for e in json.loads(rd("data/incidents.json"))["incidents"] if e.get("status") != "retracted"]
T = {e["title"] for e in J}
up = sorted({r["title"] for r in osv} & T); lo = sorted({r["title"] for r in osv_only} & T)
lo_ids = [e["id"] for e in J if e["title"] in set(lo)]
assert all(r["title"] in {x["title"] for x in osv} for r in osv)
rev = sum(1 for t in T if t[::-1] in {r["title"] for r in osv} and t[::-1] != t)
pref = collections.Counter(str(r["osv_id"]).split("-")[0] for r in ing if r.get("osv_id"))
print(f"  ingest: osv-tagged={len(osv)} osv-only-tagged={len(osv_only)}; persisted osv_id prefixes={dict(pref)}; reversed-title control={rev}")
print(f"  shipped titles: upper bound={len(up)}, lower bound={len(lo)} {lo_ids}")
sl = rd("docs/SOURCE_LICENSES.md")
for sec in ("### 2.3", "### 2.4"):
    s = sl[sl.index(sec):]; s = s[:s.index("\n### ", 5)]
    a = re.search(r"^\| Action \|(.*)$", s, re.M)
    print(f"  {sec} Action (first 200): {a.group(1).strip()[:200] if a else 'none'}")
print(f"CLAIM R58 shipped_titles_from_osv_summary lower={len(lo)} upper={len(up)} (provenance not persisted; exact figure UNVERIFIABLE offline)")
