#!/usr/bin/env python3
"""One pre-report command (W2): run every offline guard a reviewer would otherwise re-run by hand.

    python scripts/self_check.py [--base-ref origin/main] [--with-exports] [--quick]

Runs, in order, and exits non-zero if ANY fails (a step that cannot run counts as a failure):

  1  text hygiene      scripts/check_text_hygiene.py      control bytes + mojibake (pinned baseline)
  2  link hygiene      scripts/check_link_hygiene.py      relative-link + heading-anchor check across live docs
  3  stats + prose     scripts/check_stats_drift.py       marked drift, unmarked totals (incl. unseparated),
                                                          live-doc sweep (every live doc), version metadata
  4  slim projection   scripts/check_slim_projection.py   every incidents.min.json row == _slim_entry(full row)
  5  field delta       scripts/check_field_delta.py       declared-field per-entity delta vs --base-ref
  6  schema            scripts/validate.py                schema + corpus invariants
  7  doc-guard tests   pytest on the naming guard, notice/dist, release-tense and the guards above
  8  export verify     scripts/verify_data_integrity.py   only with --with-exports (needs the built trees)

Everything is offline and read-only; no network and no model call.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PY = sys.executable

DOC_GUARD_TESTS = [
    "tests/test_no_control_bytes.py", "tests/test_link_hygiene.py", "tests/test_live_docs_sweep.py",
    "tests/test_output_guards.py", "tests/test_owasp_asi_naming.py", "tests/test_notice_distribution.py",
    "tests/test_latest_release_drift.py", "tests/test_stats_docs.py", "tests/test_export_content_verify.py",
]


def steps(base_ref: str, with_exports: bool, quick: bool) -> list[tuple[str, list[str]]]:
    s = [
        ("text hygiene", [PY, "scripts/check_text_hygiene.py"]),
        ("link hygiene", [PY, "scripts/check_link_hygiene.py"]),
        ("stats drift + live-doc sweep", [PY, "scripts/check_stats_drift.py"]),
        ("slim projection", [PY, "scripts/check_slim_projection.py"]),
        ("field delta vs " + base_ref, [PY, "scripts/check_field_delta.py", "--base-ref", base_ref]),
        ("schema validate", [PY, "scripts/validate.py"]),
    ]
    if not quick:
        s.append(("doc-guard tests", [PY, "-m", "pytest", "-q", *DOC_GUARD_TESTS]))
    if with_exports:
        s.append(("export verify",
                  [PY, "scripts/verify_data_integrity.py", "--require", "docs/data,docs/taxii2,docs/misp"]))
    return s


def run_all(plan: list[tuple[str, list[str]]], cwd: Path = ROOT, out=sys.stdout) -> int:
    results = []
    for name, cmd in plan:
        t0 = time.time()
        try:
            p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace")
            rc, tail = p.returncode, (p.stdout + p.stderr).strip().splitlines()
        except OSError as ex:
            rc, tail = 127, [f"could not run: {ex}"]
        results.append((name, rc, time.time() - t0, tail))
        print(f"[self-check] {'ok  ' if rc == 0 else 'FAIL'} {name} ({time.time() - t0:.1f}s)", file=out, flush=True)
        if rc != 0:
            for line in tail[-25:]:
                print(f"    {line}", file=out)
    failed = [n for n, rc, _, _ in results if rc != 0]
    print(f"[self-check] {len(results) - len(failed)}/{len(results)} passed"
          + (f"; FAILED: {', '.join(failed)}" if failed else ""), file=out)
    return 1 if failed else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-ref", default="origin/main", help="baseline for the field-delta step (default origin/main)")
    ap.add_argument("--with-exports", action="store_true", help="also verify the built docs/data, docs/taxii2, docs/misp trees")
    ap.add_argument("--quick", action="store_true", help="skip the pytest doc-guard step")
    a = ap.parse_args(argv)
    return run_all(steps(a.base_ref, a.with_exports, a.quick))


if __name__ == "__main__":
    sys.exit(main())
