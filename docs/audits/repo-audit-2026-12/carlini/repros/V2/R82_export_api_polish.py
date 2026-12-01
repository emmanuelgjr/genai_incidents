"""R82 repro (verifier V2): the bundle of low items (07 F10-F13, F15; 06 S6-07).

Sub-claims and independent routes:
  F10 veris: tags in the RELEASE misp-feed.zip (not Pages) checked against MISP's published veris machinetag.json
      (predicate + value), counted per attribute use.
  F11 the 2026 event's attribute count, from the release zip.
  F12 API input edge cases, run against the installed 2.14.0 wheel; the rejected-CVE case is checked for EVERY
      (row, rejected cve) pair in the release asset, not one example.
  F15 py.typed: read from the wheel zip namelist.
  S6-07: two EXPORTER_VERSION constants: parsed from the scripts with ast (not grep).
  F13 (UUIDv5 / no extension-definition) is a validator warning; checked by uuid version count on the bundle.

Usage: <venv>/python -I R82_export_api_polish.py <misp dir> <veris machinetag.json> <wheel.whl> <repo root>
                                                <release incidents.min.json> <stix bundle>
Fire inputs (no-defect): a veris tag set inside the taxonomy -> not_in_taxonomy=0 (selftest line); a wheel with
py.typed -> has_py_typed=True; a by_cve that skips rejected CVEs -> rejected_matches=0.
"""
import ast
import collections
import glob
import json
import os
import re
import sys
import uuid
import zipfile

import genai_incidents as g

misp_dir, veris_path, whl, root, minj, bundle = sys.argv[1:7]

# F10
m = json.load(open(veris_path, encoding="utf-8"))
allowed = {(v["predicate"], e["value"]) for v in m["values"] for e in v["entry"]}
tagre = re.compile(r'^veris:([^=]+)="(.*)"$')


def check(tags):
    bad = collections.Counter()
    for t in tags:
        mm = tagre.match(t)
        if mm and (mm.group(1), mm.group(2)) not in allowed:
            bad[t] += 1
    return bad


print(f"CLAIM R82 F10 selftest in_taxonomy_bad={sum(check(['veris:action:hacking:variety=\"XSS\"']).values())} "
      f"made_up_bad={sum(check(['veris:action:hacking:variety=\"Nope\"']).values())}")
tags, attrs_by_event = [], {}
for f in glob.glob(os.path.join(misp_dir, "*.json")):
    if f.endswith("manifest.json"):
        continue
    ev = json.load(open(f, encoding="utf-8")).get("Event")
    if not ev:
        continue
    attrs_by_event[ev["date"][:4]] = len(ev["Attribute"])
    for a in ev["Attribute"]:
        tags += [t["name"] for t in a.get("Tag", []) if t["name"].startswith("veris:")]
bad = check(tags)
distinct = {t for t in tags}
print(f"CLAIM R82 F10 distinct_veris_tags={len(distinct)} not_in_taxonomy={len(bad)} uses={sum(bad.values())} "
      f"values={sorted(t.split('=')[1] for t in bad)}")
top = sorted(attrs_by_event.items(), key=lambda kv: -kv[1])[:3]
print(f"CLAIM R82 F11 events={len(attrs_by_event)} largest={top}")

# F12
rel = json.load(open(minj, encoding="utf-8"))["incidents"]
lower = g.by_id("inc-00001")
try:
    g.by_cve(5)
    int_ok = "no-raise"
except Exception as ex:  # noqa: BLE001
    int_ok = type(ex).__name__
y = sum(1 for _ in g.query(year="2026"))
pairs = [(r["id"], c) for r in rel for c in (r.get("rejected_cve_ids") or [])
         if r.get("status") not in ("retracted", "unverified")]
hits = sum(1 for i, c in pairs if any(e["id"] == i for e in g.by_cve(c)))
print(f"CLAIM R82 F12 by_id_lowercase={'None' if lower is None else lower['id']} by_cve_int={int_ok} "
      f"query_year_str={y} standing_rejected_pairs={len(pairs)} rejected_matches={hits}")

# F15
with zipfile.ZipFile(whl) as z:
    print(f"CLAIM R82 F15 has_py_typed={any(n.endswith('genai_incidents/py.typed') for n in z.namelist())}")

# S6-07
for s in ("export_stix.py", "export_misp.py"):
    tree = ast.parse(open(os.path.join(root, "scripts", s), encoding="utf-8").read())
    vals = [n.value.value for n in tree.body if isinstance(n, ast.Assign)
            and any(getattr(t, "id", None) == "EXPORTER_VERSION" for t in n.targets)]
    print(f"CLAIM R82 S6-07 {s} EXPORTER_VERSION={vals}")

# F13
objs = json.load(open(bundle, encoding="utf-8"))["objects"]
ver = collections.Counter(uuid.UUID(o["id"].split("--")[1]).version for o in objs)
print(f"CLAIM R82 F13 uuid_versions={dict(ver)} extension_definitions={sum(o['type'] == 'extension-definition' for o in objs)}")
