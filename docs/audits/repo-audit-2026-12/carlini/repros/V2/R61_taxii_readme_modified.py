"""R61 repro (verifier V2): the served TAXII README says tier/quality_tier/corpus/content_license changes reach
`modified` "only through an exporter-version bump"; the code and the published feeds say otherwise.

Independent routes:
 (1) text: the README sentence is read from the LIVE Pages copy and from the Release taxii2.zip copy;
 (2) code: `_CONTENT_FIELDS` is parsed with ast from scripts/merge_and_dedupe.py (the fields that move `updated`);
 (3) data: v2.13.0 vs v2.14.0 Release bundles, restricted to incident SDOs whose ONLY changed properties (besides
     `modified`) are among x_tier / x_quality_tier / x_corpus / x_content_license. If the README were right, every
     such object would keep its `modified` unless the exporter version (ms field) changed.

Usage: python -I R61_taxii_readme_modified.py <pages taxii2/README.md> <release taxii2 README.md>
                                              <repo root> <v213 stix> <v214 stix>
Fire input (no-defect): a README that lists only source_freshness as excluded, or a pair of bundles where
label-only changes leave `modified` unmoved -> `readme_claims_exclusion=False` / `label_only_moved=0`.
"""
import ast
import collections
import json
import os
import re
import sys

pages, relreadme, root, b13, b14 = sys.argv[1:6]
for label, p in (("pages", pages), ("release_zip", relreadme)):
    t = re.sub(r"\s+", " ", open(p, encoding="utf-8").read())
    m = re.search(r"not when ([^)]*?) change: those reach `modified` only through an exporter-version bump", t)
    print(f"CLAIM R61 {label} readme_claims_exclusion={bool(m)} fields={m.group(1) if m else None}")

tree = ast.parse(open(os.path.join(root, "scripts", "merge_and_dedupe.py"), encoding="utf-8").read())
cf = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
          and any(getattr(t, "id", None) == "_CONTENT_FIELDS" for t in n.targets))
named = ["tier", "quality_tier", "corpus", "content_license", "source_freshness"]
print(f"CLAIM R61 code in__CONTENT_FIELDS {{{', '.join(f'{f}: {f in cf}' for f in named)}}}")

LABELS = {"x_tier", "x_quality_tier", "x_corpus", "x_content_license"}
o13 = {o["id"]: o for o in json.load(open(b13, encoding="utf-8"))["objects"] if o["type"] == "x-genai-incident"}
o14 = {o["id"]: o for o in json.load(open(b14, encoding="utf-8"))["objects"] if o["type"] == "x-genai-incident"}
moved = kept = 0
any_label = collections.Counter()
co = collections.Counter()
per = collections.Counter()
ms = collections.Counter()
for i in o13.keys() & o14.keys():
    a, b = o13[i], o14[i]
    diff = {k for k in a.keys() | b.keys() if k != "modified" and a.get(k) != b.get(k)}
    if diff & LABELS:
        for k in diff & LABELS:
            any_label[k] += 1
        for k in diff - LABELS:
            co[k] += 1
        co["__with_no_other_change"] += not (diff - LABELS)
    if diff and diff <= LABELS:
        for k in diff:
            per[k] += 1
        if a["modified"] != b["modified"]:
            moved += 1
            ms[(a["modified"][-4:], b["modified"][-4:])] += 1
        else:
            kept += 1
print(f"CLAIM R61 label_only_changed_sdos={moved + kept} label_only_moved={moved} label_only_kept={kept} "
      f"by_field={dict(per)} ms_field_before_after={dict(ms)}")
print(f"CLAIM R61 any_label_change_by_field={dict(any_label)} co_changed_fields={dict(co.most_common())}")
