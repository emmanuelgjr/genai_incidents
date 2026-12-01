r"""N02 (V5, new): the legacy/incidents.json seed (self-described "Maintained as part of the GenAI
Security Crosswalk") supplies 87 shipped descriptions verbatim; is its upstream named on any
licence surface, and what licence does that upstream declare?
Route: read-only `gh api` raw fetch of GenAI-Security-Project/crosswalk data/incidents.json and
its LICENSE.md (and the archived emmanuelgjr/GenAI-Security-Crosswalk LICENSE.md), then:
 - count legacy descriptions present verbatim upstream,
 - count shipped rows whose description equals a legacy description,
 - grep licence surfaces for 'Crosswalk' / 'crosswalk' repo names / 'legacy/incidents.json',
 - list commit authors of upstream data/incidents.json up to 2026-05-12 (the seed commit date).
No legal conclusion is drawn. Fire-proof: the verbatim test on a deliberately altered copy of
one legacy description (one word changed) must not match upstream.
"""
import json, re, subprocess, pathlib, sys, collections
sys.stdout.reconfigure(encoding="utf-8")
ROOT = pathlib.Path(__file__).resolve().parents[6]
def rd(p): return (ROOT/p).read_text(encoding="utf-8")
def norm(s): return re.sub(r"\s+", " ", s or "").strip()
def gh(path, raw=True):
    a = ["gh", "api", path] + (["-H", "Accept: application/vnd.github.raw"] if raw else [])
    return subprocess.run(a, capture_output=True, text=True, encoding="utf-8").stdout
up = json.loads(gh("repos/GenAI-Security-Project/crosswalk/contents/data/incidents.json"))
up = up["incidents"] if isinstance(up, dict) else up
U = {norm(i.get("description")) for i in up}
L = json.loads(rd("legacy/incidents.json"))
LD = {norm(i["description"]) for i in L["incidents"]}
alt = sorted(LD)[0] + " zzalteredzz"; assert alt not in LD
lic = {r: re.search(r"Creative Commons [A-Za-z-]+ \d\.\d[^\n.]*", gh(f"repos/{r}/contents/LICENSE.md"))
       for r in ("GenAI-Security-Project/crosswalk", "emmanuelgjr/GenAI-Security-Crosswalk")}
J = json.loads(rd("data/incidents.json"))["incidents"]
ship = [e["id"] for e in J if norm(e["description"]) in LD and e.get("status") != "retracted"]
surf = {s: len(re.findall(r"(?i)security[- ]crosswalk|GenAI-Security-Project/crosswalk|legacy/incidents\.json", rd(s)))
        for s in ("NOTICE-DATA", "docs/SOURCE_LICENSES.md", ".reuse/dep5", "LICENSE-DATA", "README.md", "docs/DATASHEET.md")}
auth = collections.Counter(c["author"]["login"] if c.get("author") else c["commit"]["author"]["name"]
       for c in json.loads(gh("repos/emmanuelgjr/GenAI-Security-Crosswalk/commits?path=data/incidents.json&until=2026-05-12T23:59:59Z&per_page=100", raw=False)))
print(f"  legacy description: '{L['description'][:90]}...'")
print(f"  legacy descriptions verbatim upstream: {len(LD & U)}/{len(LD)}; fire-proof altered copy matches: {alt in U}")
print(f"  upstream LICENSE.md: { {k: (v.group(0) if v else None) for k, v in lic.items()} }")
print(f"  upstream commit authors to 2026-05-12 (archived repo): {dict(auth)}")
print(f"  licence-surface mentions: {surf}")
print(f"CLAIM N02 shipped_rows_with_legacy_json_description={len(ship)} upstream_verbatim={len(LD & U)}/{len(LD)} licence_surface_mentions={sum(v for k, v in surf.items() if k != 'README.md' and k != 'docs/DATASHEET.md')}")
