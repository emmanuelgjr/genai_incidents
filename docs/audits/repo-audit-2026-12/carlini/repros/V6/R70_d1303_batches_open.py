"""R70: D130-3 reference remediation batches 2-4 (94 rows) are not done.

Route: not the board's count. Take the batch assignments from the committed
D130-3 target list (docs/audits/reference-audit-2026-11-11/list.json) and check
each row against data/incidents.json at HEAD: is every URL the list flagged
still present in the row's references, and is the row neither unverified nor
retracted? A row counts as "still open" only if all its flagged URLs remain.

Fire-proof: batches 0-1 were remediated by D130-3a (merged 686f2f4b). The same
test on them must report most of them as NOT still-open; if it reported them
open too, the test would be blind.
"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _v6harness as H  # noqa: E402

ROOT = H.ROOT
lst = json.loads((ROOT / "docs/audits/reference-audit-2026-11-11/list.json").read_text(encoding="utf-8"))
inc = {e["id"]: e for e in json.loads((ROOT / "data/incidents.json").read_text(encoding="utf-8"))["incidents"]}

open_by_batch = collections.Counter()
size_by_batch = collections.Counter()
missing = []
for row in lst["rows"]:
    b = row["batch"]
    size_by_batch[b] += 1
    e = inc.get(row["id"])
    if e is None:
        missing.append(row["id"])
        continue
    urls = {r.get("url") for r in e.get("references") or []}
    flagged = [u for u, _rule in row["flagged"]]
    if e.get("status") in ("unverified", "retracted"):
        continue
    if flagged and all(u in urls for u in flagged):
        open_by_batch[b] += 1

later = sum(open_by_batch[b] for b in (2, 3, 4))
later_size = sum(size_by_batch[b] for b in (2, 3, 4))
done_batches = sum(open_by_batch[b] for b in (0, 1))
H.claim("R70", f"batches 2-4: {later}/{later_size} rows still carry every flagged URL at HEAD "
               f"(per batch {[open_by_batch[b] for b in (2, 3, 4)]} of {[size_by_batch[b] for b in (2, 3, 4)]}); "
               f"missing ids={len(missing)}")
H.claim("R70-fireproof", f"batches 0-1 (D130-3a, merged): {done_batches}/{size_by_batch[0] + size_by_batch[1]} still open")
