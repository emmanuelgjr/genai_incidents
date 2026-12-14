#!/usr/bin/env python3
"""D167 main-red alert: decide, and apply, ONE issue per red streak on main.

A red main used to be invisible (audit R09: 48 of the last 400 validate runs
failed, the longest red streak was 31 runs, and the weekly refresh sat red for
13 weeks before D63). The workflow .github/workflows/main-red-alert.yml is a thin
wrapper; every decision lives here so it can be tested with JSON fixtures
(tests/test_main_red.py) and the workflow never needs a live run to be trusted.

State is NOT stored. Every invocation re-reads the latest runs of the monitored
workflows on main, the head commit and the open `main-red` issues, and derives
the decision from that alone. So the handler is idempotent, tolerant of
`workflow_run` events arriving late or twice, and a re-run reuses the same issue.

Decision (see decide()):
  * any monitored workflow RED on main (its newest non-cancelled completed push
    run, or schedule run for a workflow listed in EVENTS, is failure / timed_out / startup_failure), or the watchdog finds
    validate missing / stuck for the head commit  ->  problem
  * problem and no open issue            -> open ONE issue
  * problem and an open issue            -> update it in place (extras closed)
  * no problem and an open issue         -> close it
  * issue open for more than 24 h while still red -> escalate (assignee, and the
    scheduled run goes red so the run-failed notification fires a second time)

`cancelled` runs are not red (concurrency cancels are normal) and are skipped when
counting a streak. The only I/O is `gh` against this repository; decide() is pure.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ci_status import OPTIONAL, REQUIRED, RED  # noqa: E402  (shared workflow-name constants)

# CodeQL (GitHub default setup) is deliberately NOT monitored: its runs have event
# "dynamic", not "push" (`gh run list --workflow CodeQL --branch main --event push`
# returns []), and whether a default-setup run emits `workflow_run` could not be
# measured before this workflow is on the default branch. scripts/ci_status.py still
# checks CodeQL per commit (it queries by SHA, not by event).
# Workflows that ALERT here but are not part of ci_status.py's PASS gate. "Windows tests" (R29):
# a red run on main must be seen, but making it a PASS precondition is a separate ruling (RU-15),
# and ci_status would treat its 18-28 min in-progress run as pending for every gate (FD-4b).
ALERT_ONLY = ("Windows tests",)
MONITORED = tuple(n for n in REQUIRED + OPTIONAL if n != "CodeQL") + ALERT_ONLY
VALIDATE = REQUIRED[0]
LABEL = "main-red"
TITLE = "main is red (CI)"
NO_RUN_MINUTES = 45   # head commit has no validate run this long after it was committed
STUCK_MINUTES = 40    # a validate run still queued / in progress this long after creation
ESCALATE_HOURS = 24
TRANSPARENT = frozenset({"cancelled", "skipped", "neutral", "action_required", "stale"})


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


# Events that count as "main" for a monitored workflow. Every workflow counts push runs. A
# `schedule` run is also main's own state ONLY for a workflow whose nightly run is its purpose:
# windows.yml (R29) runs nightly on main to catch a change that arrives without a merge, so a red
# nightly must alert. Other workflows' scheduled runs stay unmonitored (none of them is scheduled
# today; adding one here must be a deliberate edit of this table).
EVENTS = {"Windows tests": frozenset({"push", "schedule"})}
PUSH_ONLY = frozenset({"push"})


def events_for(name: str | None) -> frozenset:
    return EVENTS.get(name, PUSH_ONLY)


def _is_main_push(r: dict, name: str | None = None) -> bool:
    # headBranch/event are checked here as well as in the query: a fixture or a
    # future caller that forgets the filter must not turn a PR run into a main alert.
    return r.get("event") in events_for(name) and r.get("headBranch") == "main"


def streak(runs: list[dict], name: str | None = None) -> dict:
    """Consecutive red runs counted from the newest completed one."""
    ordered = sorted((r for r in runs if _is_main_push(r, name) and r.get("status") == "completed"),
                     key=lambda r: r.get("createdAt") or "", reverse=True)
    count, first_red, newest_red = 0, None, None
    for r in ordered:
        c = r.get("conclusion")
        if c in TRANSPARENT:
            continue
        if c in RED:
            count += 1
            first_red = r.get("headSha")
            newest_red = newest_red or r
            continue
        break  # success (or anything else that proves the commit green) ends the streak
    return {"count": count, "first_red_sha": first_red,
            "newest_url": newest_red.get("url") if newest_red else None,
            "newest_sha": newest_red.get("headSha") if newest_red else None}


def watchdog(head: dict | None, validate_runs: list[dict], now: datetime) -> list[str]:
    """Reasons the newest commit on main is not being validated. [] = healthy."""
    if not head:
        return []
    reasons = []
    sha = head["sha"]
    committed = _ts(head["committed_at"])
    mine = [r for r in validate_runs if _is_main_push(r) and r.get("headSha") == sha]
    if not mine and (now - committed).total_seconds() > NO_RUN_MINUTES * 60:
        reasons.append(f"no `{VALIDATE}` run exists for head commit {sha[:12]}, committed "
                       f"{int((now - committed).total_seconds() // 60)} min ago "
                       f"(threshold {NO_RUN_MINUTES} min): the run never started or was swallowed")
    for r in mine:
        if r.get("status") != "completed" and r.get("createdAt"):
            age = (now - _ts(r["createdAt"])).total_seconds() / 60
            if age > STUCK_MINUTES:
                reasons.append(f"`{VALIDATE}` run for {sha[:12]} is still {r.get('status')} after "
                               f"{int(age)} min (threshold {STUCK_MINUTES} min): {r.get('url')}")
    return reasons


def render_body(red: dict[str, dict], stale: list[str]) -> str:
    lines = ["main is red. This issue is maintained by `.github/workflows/main-red-alert.yml` "
             "(D167, `scripts/main_red.py`); it is updated in place and closes itself when "
             "every monitored workflow is green again on main.", ""]
    for name in sorted(red):
        s = red[name]
        lines.append(f"- **{name}**: red for {s['count']} consecutive run(s); first red commit "
                     f"`{s['first_red_sha']}`; newest red run {s['newest_url']} "
                     f"(commit `{s['newest_sha']}`)")
    for reason in stale:
        lines.append(f"- **watchdog**: {reason}")
    lines += ["", "Gate-on-CI rule: record no PASS and take no release step while "
              "`python scripts/ci_status.py $(git rev-parse origin/main)` is non-zero; "
              "board commits made while main is red carry `main-red` in the subject."]
    return "\n".join(lines) + "\n"


def decide(inp: dict, now: datetime) -> dict:
    wf = inp.get("workflows") or {}
    red = {}
    for name in MONITORED:
        s = streak(wf.get(name) or [], name)
        if s["count"]:
            red[name] = s
    stale = watchdog(inp.get("head_commit"), wf.get(VALIDATE) or [], now)
    issues = sorted(inp.get("open_issues") or [], key=lambda i: i["number"])
    problem = bool(red or stale)
    d = {"problem": problem, "red": sorted(red), "watchdog": stale,
         "red_streaks": {n: red[n]["count"] for n in sorted(red)},
         "first_red_sha": {n: red[n]["first_red_sha"] for n in sorted(red)},
         "action": "none", "issue": None, "close": [], "escalate": False, "title": TITLE, "body": None}
    if problem:
        d["body"] = render_body(red, stale)
        if not issues:
            d["action"] = "open"
        else:
            keep = issues[0]
            d["issue"] = keep["number"]
            d["close"] = [i["number"] for i in issues[1:]]  # duplicates, closed with a pointer
            d["action"] = "unchanged" if (keep.get("body") or "") == d["body"] else "update"
            age_h = (now - _ts(keep["createdAt"])).total_seconds() / 3600
            d["escalate"] = age_h > ESCALATE_HOURS
    elif issues:
        d["action"] = "close"
        d["close"] = [i["number"] for i in issues]
    return d


# ---- I/O (thin; exercised by tests with an injected runner) -------------------------

def gh_cli(args: list[str], stdin: str | None = None) -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True,
                          encoding="utf-8", input=stdin).stdout


def collect(repo: str, gh=gh_cli) -> dict:
    fields = "databaseId,workflowName,conclusion,status,headSha,headBranch,event,createdAt,url"
    wf = {}
    for name in MONITORED:
        wf[name] = []
        for event in sorted(events_for(name)):
            wf[name] += json.loads(gh(["run", "list", "-R", repo, "--branch", "main", "--event", event,
                                       "--workflow", name, "--limit", "50", "--json", fields]) or "[]")
    c = json.loads(gh(["api", f"repos/{repo}/commits/main"]))
    issues = json.loads(gh(["issue", "list", "-R", repo, "--label", LABEL, "--state", "open",
                            "--limit", "20", "--json", "number,createdAt,body"]) or "[]")
    return {"workflows": wf, "open_issues": issues,
            "head_commit": {"sha": c["sha"], "committed_at": c["commit"]["committer"]["date"]}}


def apply(d: dict, repo: str, owner: str | None, gh=gh_cli) -> list[str]:
    """Carry out a decision. Returns the list of gh subcommands run (for tests/logs)."""
    done = []

    def run(args, stdin=None):
        done.append(" ".join(args[:3]))
        return gh(args, stdin)

    if d["action"] == "open":
        try:
            run(["label", "create", LABEL, "-R", repo, "--color", "B60205",
                 "--description", "main is red in CI (D167)"])
        except subprocess.CalledProcessError:
            pass  # label already exists
        run(["issue", "create", "-R", repo, "--title", d["title"], "--label", LABEL,
             "--body-file", "-"], d["body"])
    elif d["action"] == "update":
        run(["issue", "edit", str(d["issue"]), "-R", repo, "--body-file", "-"], d["body"])
    if d["problem"] and d["issue"] and d["escalate"] and owner:
        run(["issue", "edit", str(d["issue"]), "-R", repo, "--add-assignee", owner])
    for n in d["close"]:
        if d["problem"]:
            msg = f"Duplicate: main-red is tracked in #{d['issue']}."
        else:
            msg = "Every monitored workflow is green again on main; closing."
        run(["issue", "close", str(n), "-R", repo, "--comment", msg])
    return done


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("decide", help="pure: decide from a JSON fixture, print the decision")
    p.add_argument("--input", required=True)
    p.add_argument("--now", required=True, help="ISO timestamp")
    r = sub.add_parser("run", help="collect with gh, decide, apply")
    r.add_argument("--repo", default=os.environ.get("GITHUB_REPOSITORY"))
    r.add_argument("--dry-run", action="store_true", help="decide and print; mutate nothing")
    r.add_argument("--fail-on-escalation", action="store_true",
                   help="exit 1 when an issue has been open > 24 h while main is still red")
    args = ap.parse_args(argv)

    if args.cmd == "decide":
        d = decide(json.load(open(args.input, encoding="utf-8")), _ts(args.now))
        print(json.dumps(d, indent=2))
        return 0

    if not args.repo:
        print("main_red: --repo or GITHUB_REPOSITORY required", file=sys.stderr)
        return 2
    d = decide(collect(args.repo), datetime.now(timezone.utc))
    print(json.dumps({k: v for k, v in d.items() if k != "body"}, indent=2))
    if args.dry_run:
        print("dry run: no issue was created, edited or closed")
    else:
        apply(d, args.repo, os.environ.get("GITHUB_REPOSITORY_OWNER"))
    out = os.environ.get("GITHUB_OUTPUT")
    if out:
        with open(out, "a", encoding="utf-8") as f:
            f.write(f"action={d['action']}\nproblem={'true' if d['problem'] else 'false'}\n"
                    f"escalate={'true' if d['escalate'] else 'false'}\n")
    if args.fail_on_escalation and d["escalate"]:
        print(f"::error::main has been red for over {ESCALATE_HOURS} h (issue #{d['issue']}); escalating")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
