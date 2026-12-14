"""D167 / audit R09: the main-red alert decision, proven to fire on JSON fixtures.

Every test feeds a committed fixture (tests/fixtures/main_red/*.json) through the
same entry point the workflow uses (scripts/main_red.py). No live workflow runs, no
GitHub API calls: `gh` is replaced by a recording fake.
"""

from __future__ import annotations

import json
import subprocess
from datetime import datetime
from pathlib import Path

import main_red

ROOT = Path(__file__).resolve().parents[1]
FIX = Path(__file__).parent / "fixtures" / "main_red"
NOW = datetime.fromisoformat("2026-12-02T12:00:00+00:00")


def load(name: str) -> dict:
    return json.loads((FIX / name).read_text(encoding="utf-8"))


def decide(name: str) -> dict:
    return main_red.decide(load(name), NOW)


def test_forced_red_with_no_issue_opens_one():
    d = decide("validate_red_no_issue.json")
    assert d["action"] == "open" and d["problem"]
    assert d["red"] == ["Validate dataset"]
    # newest two are red, the cancelled run is transparent, the success ends the streak;
    # the older failure below the success must not count.
    assert d["red_streaks"] == {"Validate dataset": 2}
    assert d["first_red_sha"] == {"Validate dataset": "b" * 40}
    assert "b" * 40 in d["body"] and "actions/runs/5" in d["body"]


def test_red_with_open_issue_updates_in_place_and_never_opens_a_second():
    d = decide("validate_red_issue_open.json")
    assert d["action"] == "update" and d["issue"] == 7
    assert d["escalate"] is False  # open for 2 h


def test_duplicate_red_event_is_a_no_op():
    """The same red delivered twice: the second pass sees the issue the first created."""
    first = decide("validate_red_no_issue.json")
    inp = load("validate_red_no_issue.json")
    inp["open_issues"] = [{"number": 11, "createdAt": "2026-12-02T11:52:00Z", "body": first["body"]}]
    second = main_red.decide(inp, NOW)
    assert second["action"] == "unchanged" and second["issue"] == 11
    assert second["close"] == []


def test_two_open_issues_keep_the_oldest_and_close_the_rest():
    d = decide("validate_red_two_issues.json")
    assert d["action"] == "update" and d["issue"] == 7 and d["close"] == [9]


def test_green_closes_the_open_issue():
    d = decide("validate_green_issue_open.json")
    assert d["action"] == "close" and d["close"] == [7] and not d["problem"]


def test_green_without_issue_does_nothing():
    d = decide("validate_green_no_issue.json")
    assert d["action"] == "none" and not d["problem"]


def test_red_pull_request_run_is_not_main_red():
    """A red run whose event is pull_request / branch is not main (headBranch+event are rechecked)."""
    assert decide("pr_red_only.json")["problem"] is False


def test_other_monitored_workflow_red_counts_and_blocks_close():
    d = decide("a11y_red_validate_green.json")
    assert d["red"] == ["Site accessibility + integrity (WS6-T5)"] and d["action"] == "open"
    inp = load("a11y_red_validate_green.json")
    inp["open_issues"] = [{"number": 3, "createdAt": "2026-12-02T11:00:00Z", "body": ""}]
    # validate is green, but a11y is still red: the issue must NOT close
    assert main_red.decide(inp, NOW)["action"] in {"update", "unchanged"}


def test_escalates_after_24_hours():
    assert decide("validate_red_issue_open_24h.json")["escalate"] is True
    assert decide("validate_red_issue_open.json")["escalate"] is False


def test_watchdog_flags_a_head_commit_with_no_validate_run():
    d = decide("watchdog_no_run.json")
    assert d["problem"] and d["red"] == [] and d["action"] == "open"
    assert "no `Validate dataset` run exists" in d["watchdog"][0]


def test_watchdog_flags_a_stuck_run():
    d = decide("validate_in_progress_stuck.json")
    assert d["problem"] and "still in_progress after 90 min" in d["watchdog"][0]


def test_watchdog_quiet_for_a_fresh_commit():
    inp = load("watchdog_no_run.json")
    inp["head_commit"]["committed_at"] = "2026-12-02T11:30:00Z"  # 30 min < 45
    assert main_red.decide(inp, NOW)["problem"] is False


def test_cli_decide_prints_the_decision(capsys):
    assert main_red.main(["decide", "--input", str(FIX / "validate_red_no_issue.json"),
                          "--now", "2026-12-02T12:00:00Z"]) == 0
    assert json.loads(capsys.readouterr().out)["action"] == "open"


class FakeGh:
    def __init__(self, fail_label=False):
        self.calls, self.fail_label = [], fail_label

    def __call__(self, args, stdin=None):
        self.calls.append((list(args), stdin))
        if args[:2] == ["label", "create"] and self.fail_label:
            raise subprocess.CalledProcessError(1, args)
        return ""


def test_apply_open_creates_label_then_one_issue_with_the_body():
    d = decide("validate_red_no_issue.json")
    gh = FakeGh(fail_label=True)  # label already exists: must be tolerated
    main_red.apply(d, "o/r", "owner", gh)
    creates = [c for c in gh.calls if c[0][:2] == ["issue", "create"]]
    assert len(creates) == 1 and creates[0][1] == d["body"] and "main-red" in creates[0][0]
    assert not [c for c in gh.calls if c[0][:2] == ["issue", "close"]]


def test_apply_update_edits_without_creating_and_escalation_assigns_owner():
    d = decide("validate_red_issue_open_24h.json")
    gh = FakeGh()
    main_red.apply(d, "o/r", "owner", gh)
    kinds = [tuple(c[0][:2]) for c in gh.calls]
    assert ("issue", "create") not in kinds and ("issue", "edit") in kinds
    assert any("--add-assignee" in c[0] and "owner" in c[0] for c in gh.calls)


def test_apply_close_closes_every_open_issue_and_unchanged_touches_nothing():
    gh = FakeGh()
    main_red.apply(decide("validate_green_issue_open.json"), "o/r", None, gh)
    assert [c[0][:3] for c in gh.calls] == [["issue", "close", "7"]]
    first = decide("validate_red_no_issue.json")
    inp = load("validate_red_no_issue.json")
    inp["open_issues"] = [{"number": 11, "createdAt": "2026-12-02T11:52:00Z", "body": first["body"]}]
    gh2 = FakeGh()
    main_red.apply(main_red.decide(inp, NOW), "o/r", None, gh2)
    assert gh2.calls == []


def test_collect_queries_main_pushes_and_shapes_the_input():
    commit = json.dumps({"sha": "c" * 40, "commit": {"committer": {"date": "2026-12-02T11:50:00Z"}}})
    seen = []

    def gh(args, stdin=None):
        seen.append(list(args))
        return commit if args[0] == "api" else "[]"

    inp = main_red.collect("o/r", gh)
    assert set(inp["workflows"]) == set(main_red.MONITORED)
    assert inp["head_commit"] == {"sha": "c" * 40, "committed_at": "2026-12-02T11:50:00Z"}
    assert inp["open_issues"] == []
    runs = [a for a in seen if a[:2] == ["run", "list"]]
    assert all("main" in a for a in runs)
    # one query per (workflow, event): push for all, plus schedule for the workflows in EVENTS
    want = sum(len(main_red.events_for(n)) for n in main_red.MONITORED)
    assert len(runs) == want and want == len(main_red.MONITORED) + 1
    ev = {(a[a.index("--workflow") + 1], a[a.index("--event") + 1]) for a in runs}
    assert ("Windows tests", "schedule") in ev and ("Windows tests", "push") in ev
    assert ("Validate dataset", "schedule") not in ev


def test_workflow_wiring():
    """The workflow must call the script, on workflow_run (main) + cron + dispatch."""
    import yaml

    path = ROOT / ".github/workflows/main-red-alert.yml"
    wf = yaml.safe_load(path.read_text(encoding="utf-8"))
    on = wf.get("on") or wf[True]
    assert on["workflow_run"]["branches"] == ["main"] and on["workflow_run"]["types"] == ["completed"]
    assert set(on["workflow_run"]["workflows"]) == set(main_red.MONITORED)
    assert "schedule" in on and "workflow_dispatch" in on
    assert wf["permissions"] == {"contents": "read", "actions": "read", "issues": "write"}
    assert "scripts/main_red.py" in path.read_text(encoding="utf-8")


def test_codeql_is_not_monitored_because_it_cannot_alert():
    """Default-setup CodeQL runs have event "dynamic"; the push-only filters could never see it."""
    assert "CodeQL" not in main_red.MONITORED
    wf = (ROOT / ".github/workflows/main-red-alert.yml").read_text(encoding="utf-8")
    import yaml
    on = yaml.safe_load(wf).get("on") or yaml.safe_load(wf)[True]
    assert "CodeQL" not in on["workflow_run"]["workflows"]


# ---- R29 / FD-4: a red NIGHTLY Windows run on main must alert ----------------------------

WIN = "Windows tests"


def _run(workflow, event, conclusion, created, rid, branch="main"):
    return {"databaseId": rid, "workflowName": workflow, "conclusion": conclusion, "status": "completed",
            "headSha": "d" * 40, "headBranch": branch, "event": event, "createdAt": created,
            "url": f"https://github.com/o/r/actions/runs/{rid}"}


def _fixture(runs_by_wf):
    base = load("validate_green_no_issue.json")
    base["workflows"].update(runs_by_wf)
    return base


def test_red_scheduled_windows_run_on_main_opens_an_issue():
    d = main_red.decide(_fixture({WIN: [_run(WIN, "schedule", "failure", "2026-12-02T03:17:00Z", 900)]}), NOW)
    assert d["problem"] and d["red"] == [WIN] and d["action"] == "open"
    assert "actions/runs/900" in d["body"]


def test_green_scheduled_windows_run_does_not_alert_and_a_later_green_ends_a_red_streak():
    ok = main_red.decide(_fixture({WIN: [_run(WIN, "schedule", "success", "2026-12-02T03:17:00Z", 901)]}), NOW)
    assert ok["problem"] is False
    runs = [_run(WIN, "schedule", "failure", "2026-12-01T03:17:00Z", 902),
            _run(WIN, "push", "success", "2026-12-02T01:00:00Z", 903)]
    assert main_red.decide(_fixture({WIN: runs}), NOW)["problem"] is False


def test_red_scheduled_run_of_another_workflow_is_declared_not_an_alert():
    """Only workflows in main_red.EVENTS count scheduled runs; validate's scheduled run stays out."""
    v = "Validate dataset"
    d = main_red.decide(_fixture({v: [_run(v, "schedule", "failure", "2026-12-02T03:17:00Z", 904)]}), NOW)
    assert d["problem"] is False
    # and a red scheduled Windows run on a branch other than main is not main either
    d = main_red.decide(_fixture({WIN: [_run(WIN, "schedule", "failure", "2026-12-02T03:17:00Z", 905, "feature")]}), NOW)
    assert d["problem"] is False


def test_collect_feeds_a_red_scheduled_windows_run_through_to_the_decision():
    """The watchdog path end to end: fake gh returns the red run only for `--event schedule`."""
    commit = json.dumps({"sha": "d" * 40, "commit": {"committer": {"date": "2026-12-02T11:50:00Z"}}})
    red = json.dumps([_run(WIN, "schedule", "failure", "2026-12-02T03:17:00Z", 906)])

    def gh(args, stdin=None):
        if args[0] == "api":
            return commit
        if args[:2] == ["run", "list"] and args[args.index("--workflow") + 1] == WIN and args[args.index("--event") + 1] == "schedule":
            return red
        return "[]"

    inp = main_red.collect("o/r", gh)
    # validate has no run for the head commit; the watchdog is a separate concern, so judge by `red`
    assert main_red.decide(inp, NOW)["red"] == [WIN]


def test_alert_job_condition_admits_scheduled_windows_runs_and_nothing_else_scheduled():
    import yaml

    wf = yaml.safe_load((ROOT / ".github/workflows/main-red-alert.yml").read_text(encoding="utf-8"))
    cond = " ".join(str(wf["jobs"]["alert"]["if"]).split())

    def evaluate(event, name, branch):
        # the condition is a small boolean expression over three workflow_run fields
        py = (cond.replace("github.event_name != 'workflow_run' ||", "").replace("&&", " and ").replace("||", " or ")
              .replace("github.event.workflow_run.head_branch", "br").replace("github.event.workflow_run.event", "ev")
              .replace("github.event.workflow_run.name", "nm"))
        return eval(py, {}, {"br": branch, "ev": event, "nm": name})  # noqa: S307 - test-local, fixed expression

    assert evaluate("schedule", WIN, "main") is True
    assert evaluate("push", "Validate dataset", "main") is True
    assert evaluate("schedule", "Validate dataset", "main") is False
    assert evaluate("schedule", WIN, "feature") is False
    assert evaluate("pull_request", WIN, "main") is False
