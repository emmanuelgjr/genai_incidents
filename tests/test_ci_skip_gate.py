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
        assert set(e.get("contexts", ["validate"])) <= {"validate", "refresh", "windows"}, e


def _run(tmp_path: Path, test_body: str, allowlist: list[dict], context="validate"):
    t = tmp_path / "test_scratch.py"
    t.write_text(textwrap.dedent(test_body), encoding="utf-8")
    (tmp_path / "pytest.ini").write_text("[pytest]" + chr(10), encoding="utf-8")
    (tmp_path / "test_other.py").write_text("def test_other():" + chr(10) + "    pass" + chr(10), encoding="utf-8")
    al = tmp_path / "allow.json"
    al.write_text(json.dumps({"skips": allowlist}), encoding="utf-8")
    env = dict(os.environ, GENAI_CI_SKIP_ALLOWLIST=str(al), GENAI_CI_SKIP_CONTEXT=context,
               PYTHONPATH=str(ROOT / "scripts"))
    env.pop("PYTEST_ADDOPTS", None)
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-ra", "-p", "ci_skip_gate", "-p", "no:cacheprovider",
         "-c", str(tmp_path / "pytest.ini"), str(t), str(tmp_path / "test_other.py")],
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


MODULE_SKIP = """
    import pytest
    pytest.skip("module needs a dependency", allow_module_level=True)
    def test_never_collected():
        pass
"""
IMPORTORSKIP = """
    import pytest
    pytest.importorskip("a_module_that_does_not_exist_w3a")
    def test_never_collected():
        pass
"""


def test_module_level_skip_is_seen_and_fails_when_unlisted(tmp_path):
    """A skipped COLLECT report (not a test report) used to be invisible to the gate."""
    p = _run(tmp_path, MODULE_SKIP, [])
    assert p.returncode == 1, p.stdout
    assert "UNLISTED SKIP test_scratch.py: 'module needs a dependency'" in p.stdout


def test_top_level_importorskip_is_seen_and_fails_when_unlisted(tmp_path):
    p = _run(tmp_path, IMPORTORSKIP, [])
    assert p.returncode == 1, p.stdout
    assert "UNLISTED SKIP test_scratch.py: " in p.stdout and "a_module_that_does_not_exist_w3a" in p.stdout


def test_listed_module_level_skips_pass_and_are_counted(tmp_path):
    p = _run(tmp_path, MODULE_SKIP, [entry("test_scratch.py", "module needs a dependency")])
    assert p.returncode == 0, p.stdout
    assert "ok: 1 skip(s), every one on the allowlist" in p.stdout
    p = _run(tmp_path, IMPORTORSKIP, [entry("test_scratch.py", "a_module_that_does_not_exist_w3a")])
    assert p.returncode == 0, p.stdout
    assert "ok: 1 skip(s)" in p.stdout


def test_missing_allowlist_file_is_a_clear_error_not_a_traceback(tmp_path):
    t = tmp_path / "test_scratch.py"
    t.write_text(textwrap.dedent(SKIPPING), encoding="utf-8")
    (tmp_path / "pytest.ini").write_text("[pytest]" + chr(10), encoding="utf-8")
    env = dict(os.environ, GENAI_CI_SKIP_ALLOWLIST=str(tmp_path / "nope.json"),
               GENAI_CI_SKIP_CONTEXT="validate", PYTHONPATH=str(ROOT / "scripts"))
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "ci_skip_gate", "-p", "no:cacheprovider",
                        "-c", str(tmp_path / "pytest.ini"), str(t)],
                       capture_output=True, text=True, env=env, cwd=tmp_path)
    assert p.returncode == 1
    assert "::error::cannot read skip allowlist" in p.stdout and "Traceback" not in p.stdout + p.stderr


def test_stale_entry_is_a_warning_not_a_failure(tmp_path):
    p = _run(tmp_path, SKIPPING, [entry("test_scratch.py::test_skips", "shallow clone"),
                                  entry("test_scratch.py::test_gone", "x")])
    assert p.returncode == 0, p.stdout
    assert "::warning::allowlist entry never seen in this run (stale?): test_scratch.py::test_gone" in p.stdout
    # an entry for another context is not reported as stale here
    p = _run(tmp_path, SKIPPING, [entry("test_scratch.py::test_skips", "shallow clone"),
                                  entry("test_scratch.py::other", "x", ["refresh"])])
    assert "stale?" not in p.stdout
