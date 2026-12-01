"""R43 repro (verifier V2): query() returns non-standing (retracted/unverified) rows, so its counts disagree with
load_incidents() and the published counts.

Independent route: expected counts are computed from the RELEASE ASSET incidents.min.json (not the wheel data the
API reads) with this script's own filter code, and from the release build_manifest incident_count; then compared
with the installed API's query()/load_incidents().

Usage: <venv with genai-incidents==2.14.0>/python -I R43_query_overcount.py <release incidents.min.json> <release build_manifest.json>
Fire input (no-defect): a dataset with no retracted/unverified rows -> every `over` is 0. The script runs that
control itself by pointing the API's loader at a copy of the data with the non-standing rows removed
(`control` lines).
"""
import json
import sys

import genai_incidents as g

rel = json.load(open(sys.argv[1], encoding="utf-8"))["incidents"]
bm = json.load(open(sys.argv[2], encoding="utf-8"))
NS = {"retracted", "unverified"}
standing = [r for r in rel if r.get("status") not in NS]

CASES = [("all", {}, lambda r: True),
         ("year=2026", {"year": 2026}, lambda r: r.get("year") == 2026),
         ("has_cve=True", {"has_cve": True}, lambda r: bool(r.get("cve_ids"))),
         ("severity=Critical", {"severity": "Critical"}, lambda r: r.get("severity") == "Critical")]


def run(tag):
    for name, kw, pred in CASES:
        api = sum(1 for _ in g.query(**kw))
        exp = sum(1 for r in standing if pred(r))
        print(f"CLAIM R43 {tag} {name} query={api} standing_from_release_asset={exp} over={api - exp}")
    print(f"CLAIM R43 {tag} load_incidents={len(g.load_incidents())} manifest_incident_count={bm['incident_count']}")


run("published")
# Control: same API code, data with the non-standing rows removed.
raw = g._load_raw()
ctrl = dict(raw, incidents=[r for r in raw["incidents"] if r.get("status") not in NS])
g._load_raw = lambda: ctrl
run("control")
