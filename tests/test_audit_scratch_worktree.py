"""D189-F2: audit-script hardening (R2-A1 worktree guard, R2-A3 pin_at ref handling).

What makes each test fail:
* test_refuses_*: fresh_worktree force-removing or reusing a path instead of refusing (the
  pre-F2 aiid_corpus_audit dryrun ran `git worktree remove --force` on whatever was there).
* test_both_scripts_share_the_guard: either dryrun script going back to its own copy.
* test_pin_at_*: pin_at treating a bad ref as "predates the pin" (the pre-F2 behaviour: any
  CalledProcessError from `git show` selected live-tag mode silently), or losing either mode.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts" / "audit"))
sys.path.insert(0, str(ROOT / "scripts"))

import aiid_corpus_audit as acc  # noqa: E402
import d189_corpus_tag_decouple as d189  # noqa: E402
import scratch_worktree as sw  # noqa: E402


def test_refuses_scratch_inside_the_repo():
    with pytest.raises(SystemExit, match="refusing"):
        sw.fresh_worktree(str(ROOT / "never-created"), "wt-x", "HEAD")
    assert not (ROOT / "never-created").exists()


def test_refusal_message_states_the_actual_relationship_in_each_case(tmp_path, monkeypatch):
    """FU-1216 (gate-d189 F2-A1): the one old message said "(inside)" for all three cases, which
    is backwards when the registered worktree lies inside the scratch dir (target == registered)."""
    reg = (tmp_path / "scratch" / "wt-x").resolve()
    reg.mkdir(parents=True)
    monkeypatch.setattr(sw, "registered_worktrees", lambda root=sw.ROOT: [reg])
    # root is a throwaway dir so only `reg` is registered
    root = tmp_path / "elsewhere"
    root.mkdir()
    cases = [
        (reg, "unused", "is the registered worktree"),                       # scratch == reg
        (reg / "sub", "unused", "is inside the registered worktree"),         # scratch inside reg
        (reg.parent, "wt-x", "the target"),                                   # reg inside scratch: target == reg
    ]
    for scratch, name, want in cases:
        with pytest.raises(SystemExit) as e:
            sw.fresh_worktree(str(scratch), name, "HEAD", root=root)
        msg = str(e.value)
        assert want in msg and str(reg) in msg, (scratch, msg)
        if want == "the target":
            assert "(inside)" not in msg and "--scratch" in msg and "is the registered worktree" in msg
    assert (reg / "sub").exists() is False  # nothing was created


def test_refuses_an_existing_target(tmp_path):
    (tmp_path / "wt-x").mkdir()
    (tmp_path / "wt-x" / "keep.txt").write_text("mine", encoding="utf-8")
    with pytest.raises(SystemExit, match="already exists"):
        sw.fresh_worktree(str(tmp_path), "wt-x", "HEAD")
    assert (tmp_path / "wt-x" / "keep.txt").read_text(encoding="utf-8") == "mine"


def test_both_scripts_share_the_guard():
    assert acc.fresh_worktree is sw.fresh_worktree
    assert d189.fresh_worktree is sw.fresh_worktree
    for script in ("aiid_corpus_audit.py", "d189_corpus_tag_decouple.py"):
        src = (ROOT / "scripts" / "audit" / script).read_text(encoding="utf-8")
        # every force-remove left is the finally-cleanup of a worktree fresh_worktree just created
        tree = ast.parse(src)
        removes = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                   and '"remove", "--force"' in (ast.get_source_segment(src, n) or "")]
        in_finally = {id(c) for t in ast.walk(tree) if isinstance(t, ast.Try)
                      for st in t.finalbody for c in ast.walk(st)}
        creates = src.count("fresh_worktree(a.scratch")
        assert removes and all(id(n) in in_finally for n in removes), script
        assert len(removes) == creates, (script, len(removes), creates)


@pytest.mark.parametrize("bad", ["no-such-ref-d189f2", "0123456789abcdef0123456789abcdef01234567"])
def test_pin_at_bad_ref_fails_loudly(bad):
    acc._pin_cache.pop(bad, None)
    with pytest.raises(SystemExit, match="not a commit"):
        acc.pin_at(bad)


def test_pin_at_pre_pin_ref_is_live_mode():
    assert acc.pin_at("8753a7fe") is None          # the 2026-11-24 audit ref: no pin file


def test_pin_at_pinned_ref_reads_the_pin():
    pin = acc.pin_at("HEAD")
    assert pin is not None and len(pin) == 1757 and pin["AIID-41"] == [
        "mit-risk-domain:1-discrimination-and-toxicity"]
