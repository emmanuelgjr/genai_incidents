r"""R73 (V5): the measurable sub-claims of the docs-truth batch, each by its own route.
 a) README example `category` list vs values in data + schema enum
 b) README lists ModelOriented/CVE-AI as a source: shipped rows citing it, ingest file size
 c) README/CONTRIBUTING tell contributors to edit data/incidents.json directly
 d) DATASHEET dedupe keys "CVE / canonical URL / fuzzy title" vs merge code naming source_id-key merges
 e) ID_POLICY rule 3 "surviving entry keeps the lower-numbered ID" vs merged deprecation records
    whose survivor is HIGHER-numbered (computed from data/id_deprecations.json)
 f) NOTICE-DATA "from this change on" (undated relative phrase on a live notice)
 g) VERSIONING step 2(ii) tells the cutter to hand-edit the README lead line that README marks
    as stats-templated (markers present)
Fire-proof: each check prints its own input text; (e) is asserted to count 0 on a synthetic
record list where every survivor is lower-numbered.
"""
import json, re, pathlib, sys
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parents[6]
def rd(p): return (ROOT/p).read_text(encoding="utf-8")
R = rd("README.md"); out = {}
J = json.loads(rd("data/incidents.json"))["incidents"]
m = re.search(r'"category": "([^"]+)"', R); listed = {x.strip() for x in m.group(1).split("|")}
data = {e["category"] for e in J}; enum = set(json.loads(rd("schema/incident.schema.json"))["properties"]["category"]["enum"])
out["a"] = (sorted(data - listed), sorted(enum - listed), sum(1 for e in J if e["category"] not in listed))
cites = sum(1 for e in J if any("ModelOriented/CVE-AI" in (r.get("url") or "") for r in e["references"]))
ing = json.loads(rd("ingest/cve_ai_curated.json")); ing = ing["incidents"] if isinstance(ing, dict) else ing
out["b"] = ("ModelOriented/CVE-AI" in R, cites, len(ing))
c1 = [i+1 for i, l in enumerate(R.splitlines()) if re.search(r"append a properly-shaped object to `data/incidents.json`|Edit `data/incidents.json` directly", l)]
c2 = [i+1 for i, l in enumerate(rd("CONTRIBUTING.md").splitlines()) if re.search(r"Edit `data/incidents.json` directly", l)]
out["c"] = (c1, c2)
ds = re.search(r"deduplicated by ([^.]+)\.", rd("docs/DATASHEET.md").replace("\n", " ")).group(1)
code = "source_id-key merges" in rd("scripts/merge_and_dedupe.py")
out["d"] = (ds, "source" in ds, code)
dep = json.loads(rd("data/id_deprecations.json")); recs = dep if isinstance(dep, list) else next(v for v in dep.values() if isinstance(v, list))
num = lambda s: int(s.split("-")[1])
def higher(rs): return [(r["from"], r["into"]) for r in rs if r.get("reason") == "merged" and isinstance(r.get("into"), str) and num(r["into"]) > num(r["from"])]
assert higher([{"from": "INC-00009", "into": "INC-00001", "reason": "merged"}]) == []
rule = "keeps the lower-numbered ID" in rd("docs/ID_POLICY.md")
out["e"] = (rule, higher(recs), "INC-07738" in rd("docs/ID_POLICY.md"))
out["f"] = ("from this change" in rd("NOTICE-DATA").replace("\n", " "),)
V = rd("docs/VERSIONING.md")
out["g"] = (bool(re.search(r"\(ii\) update the\s+README `## .{0,3}Latest release` lead line", V)), "<!-- stats:release_version -->" in R)
for k, v in out.items(): print(f"  {k}) {v}")
print(f"CLAIM R73 a_missing_categories={out['a'][0]}({out['a'][2]} rows) b_cveai_rows={out['b'][1]} c_lines=README{out['c'][0]}+CONTRIB{out['c'][1]} d_datasheet_names_source_id={out['d'][1]} e_higher_survivor_merges={len(out['e'][1])} f_relative_phrase={out['f'][0]} g_step2ii_vs_marker={all(out['g'])}")
