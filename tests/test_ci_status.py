"""scripts/ci_status.py: the gate-on-CI rule (audit R09, 04 section 6.3)."""

from __future__ import annotations

import json

import ci_status

SHA = "a" * 40
OTHER = "b" * 40
V, A11Y = "Validate dataset", "Site accessibility + integrity (WS6-T5)"


def r(wf, concl, sha=SHA, status="completed", at="2026-12-02T10:00:00Z"):
    return {"workflowName": wf, "conclusion": concl, "status": status, "headSha": sha,
            "createdAt": at, "url": f"u/{wf}/{at}"}


def code(runs, sha=SHA, **kw):
    return ci_status.decide(runs, sha, **kw)["exit"]


def test_green():
    assert code([r(V, "success")]) == 0


def test_red_required_is_1():
    assert code([r(V, "failure")]) == 1
    assert code([r(V, "timed_out")]) == 1


def test_rerun_success_supersedes_earlier_red():
    assert code([r(V, "failure", at="2026-12-02T10:00:00Z"), r(V, "success", at="2026-12-02T11:00:00Z")]) == 0
    assert code([r(V, "success", at="2026-12-02T10:00:00Z"), r(V, "failure", at="2026-12-02T11:00:00Z")]) == 1


def test_missing_in_progress_and_cancelled_required_are_not_green():
    assert code([]) == 2
    assert code([r(V, None, status="in_progress")]) == 2
    assert code([r(V, "cancelled")]) == 2
    assert code([r(V, "skipped")]) == 2


def test_run_on_a_different_sha_does_not_count():
    assert code([r(V, "success", sha=OTHER)]) == 2


def test_optional_workflow_red_fails_but_absent_does_not():
    assert code([r(V, "success"), r(A11Y, "failure")]) == 1
    assert code([r(V, "success")]) == 0
    assert code([r(V, "success"), r(A11Y, None, status="in_progress")]) == 2


def test_required_only_ignores_optional_workflows():
    runs = [r(V, "success"), r(A11Y, "failure")]
    assert code(runs, required_only=True) == 0


def test_cli_exit_codes_and_short_sha_refusal(tmp_path, capsys):
    f = tmp_path / "runs.json"
    f.write_text(json.dumps([r(V, "failure")]), encoding="utf-8")
    assert ci_status.main([SHA, "--input", str(f)]) == 1
    assert "RED" in capsys.readouterr().out
    f.write_text(json.dumps([r(V, "success")]), encoding="utf-8")
    assert ci_status.main([SHA, "--input", str(f)]) == 0
    assert ci_status.main(["abc1234", "--input", str(f)]) == 2


def test_wait_polls_until_green_then_stops():
    seq = iter([[r(V, None, status="in_progress")], [r(V, None, status="in_progress")], [r(V, "success")]])
    sleeps = []
    d = ci_status.wait(SHA, lambda: next(seq), timeout_s=600, interval_s=60, sleep=sleeps.append,
                       clock=lambda: 0.0, required_only=True)
    assert d["exit"] == 0 and sleeps == [60, 60]


def test_wait_fails_fast_on_red_and_times_out_as_not_decidable():
    sleeps = []
    assert ci_status.wait(SHA, lambda: [r(V, "failure")], 600, 60, sleeps.append, lambda: 0.0)["exit"] == 1
    assert sleeps == []
    t = iter(range(0, 10000, 100))
    d = ci_status.wait(SHA, lambda: [r(V, None, status="queued")], 300, 60, lambda s: None,
                       lambda: float(next(t)))
    assert d["exit"] == 2
