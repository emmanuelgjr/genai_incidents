"""N03 (new, hygiene): 90 published rows carry two or more references that the
build's OWN identity rule (normalize_url) says are the same URL. merge_into
collapses such duplicates (its `seen` dict is keyed by normalize_url), but a row
that never passes through merge_into keeps them: normalize_entry filters
references but never dedupes them (merge_and_dedupe.py:935-936).

Route: per row, group references by normalize_url; count rows with a repeated
key and classify the variant (scheme, www, trailing slash, fragment).
Fire-proof: run merge_into(copy_of_row, {}) on each affected row (an empty
absorbed row: changes nothing else) and recount; it must drop to 0, which shows
the count measures exactly the rule merge_into already applies.
"""
from __future__ import annotations

import copy
import sys
from collections import Counter

from _v1lib import REPO, load

sys.path.insert(0, str(REPO / "scripts"))
import merge_and_dedupe as m  # noqa: E402

rows = load(REPO, "data/incidents.json")["incidents"]


def dup_rows(rs):
    out = []
    for r in rs:
        k = Counter(m.normalize_url(x.get("url", "")) for x in r.get("references") or [])
        if any(n > 1 for n in k.values()):
            out.append(r)
    return out


bad = dup_rows(rows)
kinds = Counter()
for r in bad:
    k = Counter(m.normalize_url(x["url"]) for x in r["references"])
    key = next(u for u, n in k.items() if n > 1)
    urls = [x["url"] for x in r["references"] if m.normalize_url(x["url"]) == key]
    a, b = urls[0], urls[1]
    kinds["scheme" if a.split(":")[0] != b.split(":")[0] else "trailing-slash" if a.rstrip("/") == b.rstrip("/")
          else "fragment" if a.split("#")[0] == b.split("#")[0] else "www/case/other"] += 1
extra = sum(len(r["references"]) - len({m.normalize_url(x["url"]) for x in r["references"]}) for r in bad)
print(f"CLAIM N03 rows with references duplicated under normalize_url={len(bad)}; surplus reference entries={extra}; "
      f"variant kinds={dict(kinds)}; sample={[r['id'] for r in bad[:5]]}")
fixed = []
for r in bad:
    t = copy.deepcopy(r)
    m.merge_into(t, {"references": []})
    fixed.append(t)
print(f"CLAIM N03 fire-proof: after merge_into(row, empty) the same rows have duplicates={len(dup_rows(fixed))}")
