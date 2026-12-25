"""One-off correction of `severity` in the committed AIRI file (plan U9, approved by the user 2026-12-25).

AIRI scores each incident 1 (Negligible) to 5 (Catastrophic). The ingest read the score as 0 to 3 with 3 as
Critical, so 2 became High, 3 became Critical, and 4 and 5 fell through to the Medium default. The committed
file kept only the label, and Medium there means 1, 4 or 5. The scores are read from a saved copy of AIRI's
public page https://www.airi-navigator.com/incidents/high-severity. Only that one number is taken from it.

Each row gains `airi_severity` (the score) and gets `severity` from ingest_airi_navigator.SEVERITY_MAP. No other
field changes. The script stops if a row is not on the page, or if its score does not explain the old label.

No network, no model call. Run once, by hand:

    python scripts/rescale_airi_severity.py SAVED_PAGE.html [--record docs/audits/....json]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from ingest_airi_navigator import SEVERITY_MAP  # noqa: E402

TARGET = ROOT / "ingest" / "airi_navigator_incidents.json"
OLD_LABEL = {1: "Medium", 2: "High", 3: "Critical", 4: "Medium", 5: "Medium"}  # what the bug made of each score


def page_scores(html: str) -> dict[str, int]:
    """AIID source id -> AIRI's highest severity score, from the page's embedded data."""
    out: dict[str, int] = {}
    for part in re.split(r'(?=\{"id":"\d+","title":")', html.replace('\\"', '"'))[1:]:
        score = re.search(r'"severity":\{"direct":.*?"highest":(\d+)', part, re.S)
        if score:
            sid = "AIID-" + re.match(r'\{"id":"(\d+)"', part).group(1)
            if out.setdefault(sid, int(score.group(1))) != int(score.group(1)):
                raise SystemExit(f"[airi-rescale] {sid} has two different scores on the page")
    return out


def rescale_row(row: dict, scores: dict[str, int]) -> dict:
    sid, old = row["source_id"], row["severity"]
    if "airi_severity" in row:
        raise SystemExit(f"[airi-rescale] {sid} is already rescaled")
    score = scores.get(sid)
    if score is None:
        raise SystemExit(f"[airi-rescale] {sid}: no score on the page")
    if OLD_LABEL.get(score) != old:
        raise SystemExit(f"[airi-rescale] {sid}: score {score} does not explain the committed label {old!r}")
    return {**row, "severity": SEVERITY_MAP[str(score)], "airi_severity": score}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("page", type=Path)
    ap.add_argument("--record", type=Path)
    args = ap.parse_args(argv)
    page, before_bytes = args.page.read_bytes(), TARGET.read_bytes()
    before, scores = json.loads(before_bytes), page_scores(page.decode("utf-8"))
    after = [rescale_row(r, scores) for r in before]
    after_bytes = (json.dumps(after, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    TARGET.write_bytes(after_bytes)
    page_sha, base, result = (hashlib.sha256(b).hexdigest() for b in (page, before_bytes, after_bytes))
    print(f"[airi-rescale] {len(after)} rows\n  base   {base}\n  result {result}")
    if args.record:
        doc = {"task": "U9", "page_sha256": page_sha, "base_sha256": base, "result_sha256": result,
               "columns": ["source_id", "airi_severity", "severity_before", "severity_after"],
               "rows": [[a["source_id"], a["airi_severity"], b["severity"], a["severity"]] for b, a in zip(before, after)]}
        args.record.write_text(json.dumps(doc, ensure_ascii=False).replace('], ["', '],\n["') + "\n",
                               encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
