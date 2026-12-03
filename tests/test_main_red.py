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
    assert all("main" in a and "push" in a for a in runs) and len(runs) == len(main_red.MONITORED)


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
