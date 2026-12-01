"""H4 L2b: real-world prevalence. Across consecutive release tags (and the
release -> HEAD step), count rows whose field X changed while `updated` did
not, for every shipped field. A different route from L2's scratch builds:
it measures what consumers actually received.

Fire-proof control: content fields (merge_and_dedupe._CONTENT_FIELDS, read by
regex from HEAD) should show ~0 such rows except on retained priors (the
documented exception, DATA_DICTIONARY:17).

Read-only (`git show`). Output: L2b.out. python -B, no exec/eval.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
REPO = HERE.parents[5]
OUT: list[str] = []


def p(s: str) -> None:
    OUT.append(s)
    print(s, flush=True)


def show(rev: str, path: str):
    r = subprocess.run(["git", "show", f"{rev}:{path}"], cwd=REPO, capture_output=True)
    if r.returncode:
        return None
    return json.loads(r.stdout.decode("utf-8"))


def main() -> None:
    src = subprocess.run(["git", "show", "HEAD:scripts/merge_and_dedupe.py"], cwd=REPO,
                         capture_output=True).stdout.decode("utf-8")
    body = re.search(r"_CONTENT_FIELDS = \((.*?)\n\)", src, re.S).group(1)
    content = set(re.findall(r'"([a-z_]+)"', body))
    meta = {"id", "added", "updated", "first_seen", "last_seen"}
    revs = ["v2.10.0", "v2.11.0", "v2.12.0", "v2.13.0", "v2.14.0", "HEAD"]
    total_nc = Counter()
    total_c = Counter()
    for a, b in zip(revs, revs[1:]):
        A = show(a, "data/incidents.json"); B = show(b, "data/incidents.json")
        A = {r["id"]: r for r in A["incidents"]}; B = {r["id"]: r for r in B["incidents"]}
        nc = Counter(); cc = Counter(); cc_ret = Counter(); rows_nc_only = 0
        ex = defaultdict(list)
        for i in sorted(set(A) & set(B)):
            ra, rb = A[i], B[i]
            if ra.get("updated") != rb.get("updated"):
                continue
            ch = [k for k in (set(ra) | set(rb)) - meta if ra.get(k) != rb.get(k)]
            if not ch:
                continue
            rows_nc_only += 1
            for k in ch:
                if k in content:
                    (cc_ret if rb.get("source_status") == "retained" else cc)[k] += 1
                else:
                    nc[k] += 1
                    if len(ex[k]) < 3:
                        ex[k].append(i)
        p(f"{a} -> {b}: rows changed with `updated` unmoved = {rows_nc_only}")
        p(f"   non-content fields: {dict(sorted(nc.items()))}")
        p(f"   CONTROL content fields (non-retained): {dict(sorted(cc.items()))}; on retained rows: {dict(sorted(cc_ret.items()))}")
        p(f"   examples: {dict(ex)}")
        total_nc.update(nc); total_c.update(cc)
    p(f"CLAIM H4-L2b non-content field changes without an `updated` move, summed over {len(revs)-1} steps: "
      f"{dict(sorted(total_nc.items()))}; content-field control (non-retained): {dict(sorted(total_c.items()))}")
    (HERE / "L2b.out").write_text("\n".join(OUT) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
