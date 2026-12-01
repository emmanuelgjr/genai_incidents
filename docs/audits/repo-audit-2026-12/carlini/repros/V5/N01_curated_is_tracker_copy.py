r"""N01 (V5, new): DATA_DICTIONARY defines quality_tier `curated` as "hand-written/maintainer" and
DATASHEET calls the legacy seed "hand-written"; how many `curated` rows ship a description that
is verbatim third-party (OWASP ASI tracker) text?
Route: extract both definitions from the docs by regex; join shipped descriptions to the
Impact Summary cells of the two legacy md tables (exact, whitespace-normalised).
Fire-proof: the same join on `auto`-tier rows whose source is a CVE feed must find 0.
"""
import json, re, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[6]
def rd(p): return (ROOT/p).read_text(encoding="utf-8")
def norm(s): return re.sub(r"\s+", " ", s or "").strip()
def cells(p):
    o = set()
    for l in rd(p).splitlines():
        if l.startswith("|**"):
            x = [c.strip() for c in l.strip().strip("|").split("|")]
            if len(x) >= 3: o.add(norm(x[2]))
    return o
md = cells("legacy/ASI_Agentic_Exploits_Incidents.md") | cells("legacy/additional-exploits-incidents.md")
dd = re.search(r"`curated` \(([^)]+)\)", rd("docs/DATA_DICTIONARY.md")).group(1)
dsh = bool(re.search(r"hand-written\s+legacy seed", rd("docs/DATASHEET.md")))
J = [e for e in json.loads(rd("data/incidents.json"))["incidents"] if e.get("status") not in ("retracted", "unverified")]
cur = [e for e in J if e.get("quality_tier") == "curated"]
hit = [e["id"] for e in cur if norm(e["description"]) in md]
ctl = sum(1 for e in J if e.get("quality_tier") == "auto" and all(s.startswith(("CVE-", "GHSA-")) for s in e["source_ids"]) and norm(e["description"]) in md)
print(f"  DATA_DICTIONARY curated = '{dd}'; DATASHEET says 'hand-written legacy seed': {dsh}; control auto-CVE hits: {ctl}")
print(f"CLAIM N01 curated_rows={len(cur)} with_verbatim_OWASP_tracker_description={len(hit)} e.g. {hit[:4]}")
