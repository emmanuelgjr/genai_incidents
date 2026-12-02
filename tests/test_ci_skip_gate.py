"""CI skip allowlist (audit R14): an unlisted skip must fail the run.

The plugin is exercised for real: a scratch test tree is run with pytest in a
subprocess, with the gate switched on, and the exit status is asserted.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
from pathlib import Path

import ci_skip_gate as gate

ROOT = Path(__file__).resolve().parents[1]
ALLOWLIST = ROOT / "tests" / "ci_skip_allowlist.json"


def entry(test, reason, contexts=None):
    e = {"test": test, "reason": reason, "why": "x"}
    if contexts:
        e["contexts"] = contexts
    return e


def test_unlisted_pure_logic():
    skips = [("t.py::a", "no bash"), ("t.py::b", "shallow clone")]
    assert gate.unlisted(skips, [entry("t.py::a", "no bash")], "validate") == ["t.py::b: 'shallow clone'"]
    assert gate.unlisted(skips[:1], [entry("t.py::a", "no bash")], "validate") == []


def test_reason_must_still_match_and_context_must_be_allowed():
    skips = [("t.py::a", "tag v1 not present (shallow clone)")]
    assert gate.unlisted(skips, [entry("t.py::a", "dirty tree")], "validate")  # reason changed
    assert gate.unlisted(skips, [entry("t.py::a", "shallow clone", ["refresh"])], "validate")
    assert not gate.unlisted(skips, [entry("t.py::a", "shallow clone", ["validate"])], "validate")


def test_committed_allowlist_is_well_formed_and_justified():
    entries = gate.load_allowlist(str(ALLOWLIST))
    assert entries
    for e in entries:
        assert e["test"].startswith("tests/") and "::" in e["test"], e
        assert e["reason"].strip() and len(e["why"]) > 20, e
        assert set(e.get("contexts", ["validate"])) <= {"validate", "refresh"}, e


def _run(tmp_path: Path, test_body: str, allowlist: list[dict], context="validate"):
    t = tmp_path / "test_scratch.py"
    t.write_text(textwrap.dedent(test_body), encoding="utf-8")
    (tmp_path / "pytest.ini").write_text("[pytest]" + chr(10), encoding="utf-8")
    al = tmp_path / "allow.json"
    al.write_text(json.dumps({"skips": allowlist}), encoding="utf-8")
    env = dict(os.environ, GENAI_CI_SKIP_ALLOWLIST=str(al), GENAI_CI_SKIP_CONTEXT=context,
               PYTHONPATH=str(ROOT / "scripts"))
    env.pop("PYTEST_ADDOPTS", None)
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-ra", "-p", "ci_skip_gate", "-p", "no:cacheprovider",
         "-c", str(tmp_path / "pytest.ini"), str(t)],
        capture_output=True, text=True, env=env, cwd=tmp_path)


SKIPPING = """
    import pytest
    def test_ok():
        pass
    def test_skips():
        pytest.skip("shallow clone")
"""


def test_unlisted_skip_fails_the_session(tmp_path):
    p = _run(tmp_path, SKIPPING, [])
    assert p.returncode == 1, p.stdout
    assert "UNLISTED SKIP" in p.stdout and "test_skips" in p.stdout


def test_listed_skip_passes(tmp_path):
    p = _run(tmp_path, SKIPPING, [entry("test_scratch.py::test_skips", "shallow clone")])
    assert p.returncode == 0, p.stdout
    assert "every one on the allowlist" in p.stdout


def test_skip_in_a_context_it_is_not_allowed_in_fails(tmp_path):
    p = _run(tmp_path, SKIPPING, [entry("test_scratch.py::test_skips", "shallow clone", ["refresh"])])
    assert p.returncode == 1


def test_xfail_is_not_a_skip(tmp_path):
    body = """
        import pytest
        @pytest.mark.xfail(reason="known")
        def test_x():
            assert False
    """
    assert _run(tmp_path, body, []).returncode == 0


def test_gate_is_inert_without_the_env_var(tmp_path):
    t = tmp_path / "test_scratch.py"
    t.write_text(textwrap.dedent(SKIPPING), encoding="utf-8")
    (tmp_path / "pytest.ini").write_text("[pytest]" + chr(10), encoding="utf-8")
    env = {k: v for k, v in os.environ.items() if not k.startswith("GENAI_CI_SKIP")}
    env["PYTHONPATH"] = str(ROOT / "scripts")
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "ci_skip_gate", "-p", "no:cacheprovider",
                        "-c", str(tmp_path / "pytest.ini"), str(t)],
                       capture_output=True, text=True, env=env, cwd=tmp_path)
    assert p.returncode == 0 and "CI skip allowlist" not in p.stdout
