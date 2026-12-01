"""R03 repro (verifier V2): every STIX attack-pattern carries the same ATLAS URL.

Independent route: the auditor counted URLs in the Release asset. This reads any bundle given (run on the LIVE
Pages copy and on the v2.13.0 Release asset), and for each attack-pattern compares its URL against the URL derived
from its OWN external_id (expected: ATLAS_URL + external_id, or + its parent technique). It does not call the
exporter.

Usage: python -I R03_attack_pattern_urls.py <bundle.json> [<bundle.json> ...]
Fire input (no-defect): a bundle whose attack-pattern URLs embed their own technique id -> distinct_urls equals
n_attack_patterns and url_mentions_own_id equals n_attack_patterns. Demonstrated on a scratch build with the
one-line fix (see V2-round1.md).
"""
import collections
import json
import sys

for path in sys.argv[1:]:
    with open(path, encoding="utf-8") as f:
        objs = json.load(f)["objects"]
    aps = [o for o in objs if o["type"] == "attack-pattern"]
    urls = collections.Counter()
    own = 0
    for o in aps:
        ref = o["external_references"][0]
        urls[ref["url"]] += 1
        tid = ref["external_id"]            # e.g. AML.T0051.000
        parent = ".".join(tid.split(".")[:2])  # AML.T0051
        if ref["url"].endswith(tid) or ref["url"].endswith(parent):
            own += 1
    print(f"CLAIM R03 {path.replace(chr(92), '/').split('/')[-3:]} n_attack_patterns={len(aps)} "
          f"distinct_urls={len(urls)} url_mentions_own_id={own} most_common={urls.most_common(1)}")
