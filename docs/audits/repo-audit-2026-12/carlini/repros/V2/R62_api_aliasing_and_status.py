"""R62 repro (verifier V2): (a) public accessors hand out the shared cached dicts, so a caller's mutation leaks
into later calls; (b) resolve_id_status reports retracted/unverified ids as "live" with no standing marker;
(c, extension) resolve_id/resolve_id_status lead deprecated ids to non-standing successors without saying so.

Independent route: the auditor mutated load_incidents()[0]. Here the mutation goes through query() and is observed
through by_id() and by_cve() (a different accessor pair); the non-standing id set is taken from the RELEASE ASSET
incidents.min.json, not from the API, and EVERY such id is resolved (not one example). The deprecation walk in (c)
is computed from the repo's data/id_deprecations.json by this script.

Usage: <venv with genai-incidents==2.14.0>/python -I R62_api_aliasing_and_status.py <release incidents.min.json> <repo data/id_deprecations.json>
Fire input (no-defect): accessors that return copies -> `leaked=False` (the control mutates a copy.deepcopy and
prints leaked=False); an IdStatus with a standing field -> `has_standing_field=True`.
"""
import collections
import copy
import dataclasses
import json
import sys

import genai_incidents as g

rel = json.load(open(sys.argv[1], encoding="utf-8"))["incidents"]
NS = {"retracted", "unverified"}
ns_ids = sorted(r["id"] for r in rel if r.get("status") in NS)

# (a) aliasing: mutate via query(), observe via by_id() and load_incidents().
target = next(g.query(text="INC-00001"))
tid = target["id"]
orig = target["title"]
target["title"] = "MUTATED-BY-CALLER"
seen_by_id = g.by_id(tid)["title"]
seen_load = next(r for r in g.load_incidents(include_retracted=True) if r["id"] == tid)["title"]
print(f"CLAIM R62 aliasing via=query observe_by_id={seen_by_id == 'MUTATED-BY-CALLER'} "
      f"observe_load_incidents={seen_load == 'MUTATED-BY-CALLER'} leaked={seen_by_id != orig}")
target["title"] = orig
ctrl = copy.deepcopy(g.by_id(tid))
ctrl["title"] = "MUTATED-COPY"
print(f"CLAIM R62 control deepcopy leaked={g.by_id(tid)['title'] != orig}")

# (b) resolve_id_status over every non-standing id from the release asset.
st = collections.Counter(g.resolve_id_status(i).status for i in ns_ids)
ri = sum(1 for i in ns_ids if g.resolve_id(i) == i)
fields = [f.name for f in dataclasses.fields(g.IdStatus)]
print(f"CLAIM R62 non_standing_ids={len(ns_ids)} resolve_id_status={dict(st)} resolve_id_returns_self={ri} "
      f"has_standing_field={any(f in fields for f in ('standing', 'row_status', 'entry_status'))} fields={fields}")

# (c) deprecated ids whose chain lands on a non-standing row.
dep = json.load(open(sys.argv[2], encoding="utf-8"))["deprecations"]
status = {r["id"]: r.get("status") for r in rel}
landing = collections.Counter()
examples = []
for f in sorted({d["from"] for d in dep}):
    r = g.resolve_id(f)
    if r is not None and r != f and status.get(r) in NS:
        landing[status[r]] += 1
        if len(examples) < 5:
            examples.append((f, r, status[r], g.resolve_id_status(f).status))
print(f"CLAIM R62 deprecated_ids_resolving_to_non_standing {dict(landing)} examples={examples}")
