#!/usr/bin/env python3
"""required-gate aggregate (audit R13, 04 section 6.2 item 2).

The `required-gate` job in .github/workflows/validate.yml runs with `if: always()`
and `needs: [validate]`, and passes `toJSON(needs)` in $NEEDS_JSON. It must be red
unless EVERY needed job concluded `success`:

  failure    -> red (obviously)
  cancelled  -> red (fail-fast or a timeout used to hide the leg that never finished)
  skipped    -> red (a skipped needed job proves nothing; GitHub treats a skipped
                required check as passing, which is the hole this job closes)

Anything that is not exactly "success" fails, so a new unknown result value also
fails closed. Stdlib only; no network.
"""

from __future__ import annotations

import json
import os
import sys


def evaluate(needs: dict) -> list[str]:
    """Return the problems; [] means every needed job succeeded (and there was one)."""
    if not needs:
        return ["no needed jobs were reported: the gate would pass vacuously"]
    return [f"job '{name}' result is '{info.get('result')}', not 'success'"
            for name, info in sorted(needs.items()) if info.get("result") != "success"]


def main() -> int:
    raw = os.environ.get("NEEDS_JSON", "")
    try:
        needs = json.loads(raw)
    except json.JSONDecodeError:
        print("::error::required-gate: NEEDS_JSON missing or not JSON")
        return 1
    problems = evaluate(needs)
    for p in problems:
        print(f"::error::required-gate: {p}")
    if not problems:
        print(f"required-gate: all {len(needs)} needed job(s) succeeded")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
