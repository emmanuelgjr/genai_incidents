#!/usr/bin/env python3
"""Is CI green on this exact commit? (audit R09, 04 section 6.3 gate-on-CI rule.)

    python scripts/ci_status.py <sha> [-R owner/repo]        # live, via `gh`
    python scripts/ci_status.py <sha> --input runs.json      # offline fixture

Exit 0 only when every REQUIRED workflow has a completed `success` run on that
exact SHA and no OPTIONAL workflow that ran on it is red. Exit 1 = a workflow is
red. Exit 2 = not decidable yet (required run missing or still running). Both
non-zero codes mean "do not record a PASS / do not proceed with a release step".

Why a script: the rule "after every merge wait for validate to go green" lived in
prose (PROGRESS.md D166) and a red main stayed invisible for 1.5 days. This makes
the rule mechanical and testable. Per workflow the LATEST run on the SHA decides
(a re-run that succeeds supersedes the red attempt). OPTIONAL workflows
(a11y, Pages, CodeQL) are path-filtered or scheduled by GitHub, so a missing run
is not a failure, but a red one is.

The only I/O is `gh run list` against this repository (same class as
scripts/refresh_overdue.py's caller); the decision function is pure.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time

REQUIRED = ("Validate dataset",)
OPTIONAL = (
    "Site accessibility + integrity (WS6-T5)",
    "Deploy GitHub Pages",
    "CodeQL",
    "Windows tests",  # R29: windows.yml runs on every PR/main push and nightly; a red one must not be silent
)
RED = frozenset({"failure", "timed_out", "startup_failure"})
# Conclusions that are neither red nor a pass: they do not satisfy a REQUIRED
# workflow ("cancelled" and "skipped" prove nothing about the commit).
NOT_A_PASS = frozenset({"cancelled", "skipped", "neutral", "action_required", "stale", None, ""})


def decide(runs: list[dict], sha: str, required_only: bool = False) -> dict:
    """runs: dicts with workflowName, conclusion, status, headSha, createdAt, url."""
    latest: dict[str, dict] = {}
    for r in runs:
        if r.get("headSha") != sha:
            continue
        name = r.get("workflowName")
        if name not in latest or (r.get("createdAt") or "") > (latest[name].get("createdAt") or ""):
            latest[name] = r
    red, pending, ok, missing = [], [], [], []
    for name in REQUIRED if required_only else REQUIRED + OPTIONAL:
        r = latest.get(name)
        if r is None:
            if name in REQUIRED:
                missing.append(name)
            else:
                ok.append(f"{name} (no run)")
            continue
        if r.get("status") != "completed":
            pending.append(name)
        elif r.get("conclusion") in RED:
            red.append(name)
        elif r.get("conclusion") == "success":
            ok.append(name)
        elif name in REQUIRED:
            pending.append(f"{name} ({r.get('conclusion')})")
        else:
            ok.append(f"{name} ({r.get('conclusion')})")
    if red:
        code = 1
    elif pending or missing:
        code = 2
    else:
        code = 0
    return {"sha": sha, "exit": code, "red": red, "pending": pending,
            "missing_required": missing, "ok": ok,
            "urls": {n: latest[n].get("url") for n in latest}}


def fetch_runs(sha: str, repo: str | None) -> list[dict]:
    cmd = ["gh", "run", "list", "--commit", sha, "--limit", "100", "--json",
           "workflowName,conclusion,status,headSha,createdAt,url,event"]
    if repo:
        cmd += ["-R", repo]
    out = subprocess.run(cmd, check=True, capture_output=True, text=True, encoding="utf-8").stdout
    return json.loads(out)


def wait(sha: str, fetch, timeout_s: float, interval_s: float, sleep=time.sleep,
         clock=time.monotonic, required_only: bool = False) -> dict:
    """Poll until the commit is decidable (green or red) or `timeout_s` elapses.

    Used by pages.yml: a deploy waits for validate on the same SHA. Red returns at
    once (exit 1); running/missing keeps polling; timing out returns exit 2.
    """
    start = clock()
    while True:
        d = decide(fetch(), sha, required_only)
        if d["exit"] != 2 or clock() - start >= timeout_s:
            return d
        sleep(interval_s)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("sha", help="full 40-hex commit SHA (e.g. $(git rev-parse origin/main))")
    ap.add_argument("-R", "--repo")
    ap.add_argument("--input", help="JSON list of runs instead of calling gh (tests)")
    ap.add_argument("--required-only", action="store_true",
                    help="gate on the REQUIRED workflows only (pages.yml: validate)")
    ap.add_argument("--wait", type=float, default=0, metavar="SECONDS",
                    help="poll up to this long for a decidable state (gh mode only)")
    args = ap.parse_args(argv)
    if len(args.sha) != 40 or any(c not in "0123456789abcdef" for c in args.sha):
        print("ci_status: pass the full 40-hex SHA (a short SHA matches no run and would look 'missing')",
              file=sys.stderr)
        return 2
    if args.input:
        d = decide(json.load(open(args.input, encoding="utf-8")), args.sha, args.required_only)
    else:
        d = wait(args.sha, lambda: fetch_runs(args.sha, args.repo), args.wait, 60,
                 required_only=args.required_only)
    verdict = {0: "GREEN", 1: "RED", 2: "NOT DECIDABLE (missing or still running)"}[d["exit"]]
    print(f"ci_status {args.sha[:12]}: {verdict}")
    for k in ("red", "pending", "missing_required", "ok"):
        if d[k]:
            print(f"  {k}: {', '.join(d[k])}")
    return d["exit"]


if __name__ == "__main__":
    sys.exit(main())
