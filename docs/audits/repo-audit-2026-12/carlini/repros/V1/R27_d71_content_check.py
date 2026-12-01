"""R27: the D71 content check is vacuous while held inputs equal HEAD.

Independent route: (1) a REAL published AIID-sourced row from HEAD (not a
synthetic one) as `prev`, a copy with description+severity changed as `cur`;
call the gate with pair_inputs_changed False / True. (2) Reachability inside
main(): _run_refresh_gate passes `pair_inputs_changed=held_changed` only AFTER
_check_oecd_lift_precondition(held_changed), which raises whenever held_changed
is True while REQUIRED_SUPPRESSION_MARKER_SHA256 is None. So I call the
precondition with True and read the pinned constant: if it raises, the content
branch can never decide a real build's outcome (False -> skipped; True -> the
build already stopped). (3) Is the flag-only compensation wired? grep the
refresh workflow for the D120 report.

Fire-proof: step (1) prints held=True for the True call; if the content check
were broken outright it would print held=False for both, and the claim would be
mis-stated rather than confirmed.
"""
from __future__ import annotations

import copy
import json
import sys
import tempfile
from pathlib import Path

from _v1lib import REPO, load

sys.path.insert(0, str(REPO / "scripts"))
import merge_and_dedupe as m  # noqa: E402

rows = load(REPO, "data/incidents.json")["incidents"]
prev = next(r for r in rows if any(s.startswith("AIID-") for s in r["source_ids"])
            and not any(s.startswith("OECD-AIM-") for s in r["source_ids"]))
cur = copy.deepcopy(prev)
cur["description"] = prev["description"] + " (changed by a V1 probe)"
cur["severity"] = "Critical" if prev["severity"] != "Critical" else "Low"
with tempfile.TemporaryDirectory() as td:
    ap = Path(td) / "approvals.json"
    ap.write_text(json.dumps({"approvals": []}), encoding="utf-8")
    res = {}
    for flag in (False, True):
        try:
            m._check_refresh_merge_authorization([prev], [cur], [], approval_path=ap,
                                                 pair_inputs_changed=flag)
            res[flag] = "passed (not held)"
        except SystemExit as exc:
            res[flag] = "HELD: " + str(exc).splitlines()[1][:90].strip()
print(f"CLAIM R27 unit on real row {prev['id']} ({prev['source_ids'][:2]}): "
      f"pair_inputs_changed=False -> {res[False]}; True -> {res[True]}")

try:
    m._check_oecd_lift_precondition(True)
    pre = "returned"
except SystemExit:
    pre = "raised OecdLiftPreconditionError"
print(f"CLAIM R27 reachability: REQUIRED_SUPPRESSION_MARKER_SHA256={m.REQUIRED_SUPPRESSION_MARKER_SHA256!r}; "
      f"_check_oecd_lift_precondition(True) {pre}; held files={list(m._PAIR_INPUT_FILES)}; "
      f"lifted (never held) files={list(m._AIID_LIFTED_FILES)}")
wf = (REPO / ".github/workflows/auto-refresh.yml").read_text(encoding="utf-8")
print(f"CLAIM R27 compensation: auto-refresh.yml runs aiid_change_report.py={'aiid_change_report.py' in wf}; "
      f"check_corpus_flips.py={'check_corpus_flips.py' in wf}")
