"""scripts/ci_required_gate.py: the `required-gate` aggregate (audit R13).

Inputs that must make it FAIL: a failed leg, a cancelled leg (fail-fast), a skipped
needed job, an empty needs map, and garbage in NEEDS_JSON.
"""

from __future__ import annotations

import json
from pathlib import Path

import ci_required_gate as gate
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


def needs(**results):
    return {k: {"result": v, "outputs": {}} for k, v in results.items()}


def test_all_success_passes():
    assert gate.evaluate(needs(validate="success")) == []


@pytest.mark.parametrize("result", ["failure", "cancelled", "skipped", "timed_out", "", "something_new"])
def test_anything_but_success_fails(result):
    problems = gate.evaluate(needs(validate=result))
    assert problems and "validate" in problems[0]


def test_one_bad_job_among_good_fails():
    assert len(gate.evaluate(needs(a="success", b="skipped", c="success"))) == 1


def test_empty_needs_fails_closed():
    assert gate.evaluate({}) != []


def test_main_exit_codes(monkeypatch, capsys):
    monkeypatch.setenv("NEEDS_JSON", json.dumps(needs(validate="success")))
    assert gate.main() == 0
    monkeypatch.setenv("NEEDS_JSON", json.dumps(needs(validate="cancelled")))
    assert gate.main() == 1
    assert "::error::required-gate" in capsys.readouterr().out
    monkeypatch.setenv("NEEDS_JSON", "not json")
    assert gate.main() == 1
    monkeypatch.delenv("NEEDS_JSON")
    assert gate.main() == 1


def test_validate_workflow_wires_the_gate_to_every_job():
    wf = yaml.safe_load((ROOT / ".github/workflows/validate.yml").read_text(encoding="utf-8"))
    jobs = wf["jobs"]
    g = jobs["required-gate"]
    others = sorted(j for j in jobs if j != "required-gate")
    # every other job must be a need of the gate, or a new job escapes it
    assert sorted(g["needs"]) == others
    assert "always()" in g["if"], "gate must run when a needed job failed or was cancelled"
    assert jobs["validate"]["strategy"]["fail-fast"] is False
    step = next(s for s in g["steps"] if "NEEDS_JSON" in (s.get("env") or {}))
    assert "toJSON(needs)" in step["env"]["NEEDS_JSON"]
    assert "ci_required_gate.py" in step["run"]
