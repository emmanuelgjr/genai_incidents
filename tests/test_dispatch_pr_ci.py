"""R24: EXECUTE the reusable dispatch-pr-ci.yml script against a fake `gh`.

The structural checks in test_auto_refresh_workflow.py pin the shape (permissions, no
checkout, command position). They cannot tell whether the status machine is right, and a
live refresh runs it at most weekly. So this extracts the step's `run:` text exactly as
the workflow carries it and runs it under bash with a `gh` that serves canned run lists
and logs every status POST. Each case names the input that makes the mirror post a
different status; the wrong-head case is the one that proves the headSha filter fires.

Not proven here (needs a live refresh after merge): that GitHub accepts the POST with
GITHUB_TOKEN + `statuses: write`, that the status shows on the PR, and the real shape
of `gh run list --json` output for a dispatched run.
"""

from __future__ import annotations

import json
import os
import stat
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_auto_refresh_workflow import REUSABLE, _find_bash  # noqa: E402

SHA = "a" * 40
OTHER_SHA = "b" * 40
T_AFTER = "2999-01-01T00:00:00Z"   # a createdAt later than the script's t0
T_BEFORE = "2000-01-01T00:00:00Z"  # an earlier dispatched run (a previous week's)

FAKE_GH = r"""#!/bin/bash
# fake gh: canned answers from $FAKE/, every status POST appended to $FAKE/posts.log
if [ "$1" = "api" ] && [ "$2" = "-X" ]; then
  # api -X POST <endpoint> ...: only the real statuses endpoint of the real head is accepted
  [ "$4" = "repos/o/r/statuses/$FAKE_HEAD_SHA" ] || { echo "fake gh: 404 for POST $4" >&2; exit 1; }
  shift 3
  printf '%s\n' "POST $*" >> "$FAKE/posts.log"
  [ -f "$FAKE/post_fails" ] && exit 1
  exit 0
elif [ "$1" = "api" ]; then
  # GET: only the branch ref resolves, to the branch head; any other endpoint is an error
  [ -f "$FAKE/no_sha" ] && exit 1
  [ "$2" = "repos/o/r/git/ref/heads/$FAKE_BRANCH" ] || { echo "fake gh: 404 for GET $2" >&2; exit 1; }
  printf '%s\n' "$FAKE_HEAD_SHA"
elif [ "$1 $2" = "workflow run" ]; then
  printf '%s\n' "$3" >> "$FAKE/dispatched.log"
  if [ -f "$FAKE/dispatch_fails_$3" ]; then exit 1; fi
elif [ "$1 $2" = "run list" ]; then
  wf="$4"
  [ -f "$FAKE/runs_$wf.json" ] && cat "$FAKE/runs_$wf.json" || echo '[]'
else
  echo "fake gh: unexpected $*" >&2; exit 2
fi
"""


def _script() -> str:
    wf = yaml.safe_load(REUSABLE.read_text(encoding="utf-8"))
    return "\n".join(s["run"] for s in wf["jobs"]["dispatch"]["steps"] if "run" in s)


def _run(tmp_path: Path, runs: dict[str, list[dict]], *, env_extra=None, files=()):
    bash = _find_bash()
    if bash is None:
        pytest.skip("no usable bash+git available")
    fake = tmp_path / "fake"
    binp = tmp_path / "bin"
    fake.mkdir()
    binp.mkdir()
    gh = binp / "gh"
    gh.write_bytes(FAKE_GH.encode())  # bytes: text mode would write CRLF on Windows and break bash
    gh.chmod(gh.stat().st_mode | stat.S_IEXEC)
    py = binp / "python3"  # the runner has python3; a dev box may not (Windows Store alias)
    py.write_bytes(f'#!/bin/bash\nexec "{Path(sys.executable).as_posix()}" "$@"\n'.encode())
    py.chmod(py.stat().st_mode | stat.S_IEXEC)
    for wf, rows in runs.items():
        (fake / f"runs_{wf}.json").write_text(json.dumps(rows), encoding="utf-8")
    for f in files:
        (fake / f).write_text("1", encoding="utf-8")
    env = {**os.environ, "FAKE": fake.as_posix(), "FAKE_HEAD_SHA": SHA, "FAKE_BRANCH": "auto-refresh/data", "GITHUB_REPOSITORY": "o/r",
           "BRANCH": "auto-refresh/data", "WORKFLOWS": "validate.yml a11y.yml", "GH_TOKEN": "x",
           "POLL_SECONDS": "0", "START_WAIT_SECONDS": "300", "MAX_WAIT_SECONDS": "300",
           "PATH": binp.as_posix() + os.pathsep + os.environ["PATH"], **(env_extra or {})}
    r = subprocess.run([bash, "-s"], input=_script().encode(), env=env, capture_output=True, timeout=120)
    posts = (fake / "posts.log").read_text(encoding="utf-8").splitlines() if (fake / "posts.log").exists() else []
    dispatched = (fake / "dispatched.log").read_text(encoding="utf-8").split() if (fake / "dispatched.log").exists() else []
    return r.returncode, r.stdout.decode(), r.stderr.decode(), posts, dispatched


def run_row(status="completed", conclusion="success", sha=SHA, created=T_AFTER, rid=7):
    return {"databaseId": rid, "headSha": sha, "createdAt": created, "url": f"https://x/runs/{rid}",
            "status": status, "conclusion": conclusion}


def states(posts: list[str]) -> dict[str, list[str]]:
    """context -> ordered list of states posted."""
    out: dict[str, list[str]] = {}
    for p in posts:
        ctx = next(x for x in p.split(" -f ") if x.startswith("context="))[len("context="):]
        st = next(x for x in p.split(" -f ") if x.startswith("state="))[len("state="):]
        out.setdefault(ctx.strip(), []).append(st.split(" ")[0])
    return out


V, A = "dispatched-ci / validate", "dispatched-ci / a11y"


def test_both_runs_succeed_posts_pending_then_success_for_each(tmp_path):
    rc, out, err, posts, dispatched = _run(tmp_path, {"validate.yml": [run_row()], "a11y.yml": [run_row(rid=8)]})
    assert rc == 0, err
    assert dispatched == ["validate.yml", "a11y.yml"]
    got = states(posts)
    assert got[V] == ["pending", "success"] and got[A] == ["pending", "success"], posts
    assert any("target_url=https://x/runs/7" in p for p in posts)  # the status links to the run
    assert posts and all(p.startswith(f"POST repos/o/r/statuses/{SHA} ") for p in posts), posts


def test_a_failed_validate_run_posts_failure_not_success(tmp_path):
    rc, _out, _err, posts, _d = _run(tmp_path, {"validate.yml": [run_row(conclusion="failure")], "a11y.yml": [run_row()]})
    assert rc == 0
    got = states(posts)
    assert got[V][-1] == "failure" and got[A][-1] == "success", posts


def test_cancelled_run_is_error_not_success(tmp_path):
    rc, *_rest, posts, _d = _run(tmp_path, {"validate.yml": [run_row(conclusion="cancelled")], "a11y.yml": [run_row()]})
    assert rc == 0 and states(posts)[V][-1] == "error", posts


def test_failed_dispatch_posts_error_and_the_other_workflow_still_runs(tmp_path):
    rc, out, err, posts, dispatched = _run(
        tmp_path, {"validate.yml": [run_row()], "a11y.yml": [run_row()]}, files=["dispatch_fails_a11y.yml"])
    assert rc == 0
    got = states(posts)
    assert got[A] == ["error"], posts            # no pending first: it never started
    assert got[V][-1] == "success"
    assert "could not dispatch a11y.yml" in out + err


def test_no_run_ever_appearing_is_an_error_status(tmp_path):
    rc, *_rest, posts, _d = _run(tmp_path, {"validate.yml": [], "a11y.yml": []}, env_extra={"START_WAIT_SECONDS": "0"})
    assert rc == 0
    assert states(posts)[V] == ["pending", "error"] and states(posts)[A] == ["pending", "error"], posts


def test_a_run_on_another_head_is_not_taken_for_ours(tmp_path):
    """The headSha filter: a green run on a different commit must not turn this head green."""
    rc, *_rest, posts, _d = _run(
        tmp_path, {"validate.yml": [run_row(sha=OTHER_SHA)], "a11y.yml": [run_row()]}, env_extra={"START_WAIT_SECONDS": "0"})
    assert rc == 0
    assert states(posts)[V][-1] == "error", posts


def test_a_run_from_before_this_dispatch_is_not_taken_for_ours(tmp_path):
    """The createdAt >= t0 filter: last week's green dispatched run on the same branch."""
    rc, *_rest, posts, _d = _run(
        tmp_path, {"validate.yml": [run_row(created=T_BEFORE)], "a11y.yml": [run_row()]}, env_extra={"START_WAIT_SECONDS": "0"})
    assert rc == 0
    assert states(posts)[V][-1] == "error", posts


def test_a_run_that_never_finishes_gives_up_with_error(tmp_path):
    rc, *_rest, posts, _d = _run(
        tmp_path, {"validate.yml": [run_row(status="in_progress", conclusion=None)], "a11y.yml": [run_row()]},
        env_extra={"MAX_WAIT_SECONDS": "0"})
    assert rc == 0
    got = states(posts)
    assert got[V][-1] == "error" and "gave up" in "".join(posts), posts
    assert got[A][-1] == "success"


def test_unresolvable_head_still_dispatches_posts_nothing_and_exits_zero(tmp_path):
    rc, out, err, posts, dispatched = _run(
        tmp_path, {"validate.yml": [run_row()], "a11y.yml": [run_row()]}, files=["no_sha"])
    assert rc == 0 and dispatched == ["validate.yml", "a11y.yml"] and posts == []
    assert "no commit statuses will be posted" in out + err


def test_status_post_failures_never_flip_the_exit_code(tmp_path):
    rc, out, err, posts, _d = _run(tmp_path, {"validate.yml": [run_row()], "a11y.yml": [run_row()]}, files=["post_fails"])
    assert rc == 0 and "could not post commit status" in out + err


def test_a_wrong_branch_ref_resolves_nothing_so_no_status_is_posted(tmp_path):
    """The head is read from git/ref/heads/<BRANCH>; the fake 404s any other ref, so a script
    that read the wrong ref would post nothing (or to the wrong sha) and this fails."""
    rc, out, err, posts, dispatched = _run(
        tmp_path, {"validate.yml": [run_row()], "a11y.yml": [run_row()]}, env_extra={"BRANCH": "main"})
    assert rc == 0 and posts == [] and "no commit statuses will be posted" in out + err


# W3b-F (c): the inputs are validated before any gh call. Each case is a bad input that must
# be refused with an ::error:: and ZERO dispatches and ZERO statuses (control: the good
# default inputs, every other test in this file, still dispatch both).
@pytest.mark.parametrize("workflows", [
    "validate.yml evil.yml",                   # a workflow outside the allowlist
    "release.yml",                             # a real, privileged workflow of this repo
    "validate.yml;touch pwned",                # shell metacharacter in a name
    "../x.yml",                                # path traversal
    "*",                                       # a glob the unquoted expansion would have expanded
    "",                                        # nothing at all
    "VALIDATE.YML",                            # case-sensitive allowlist
    "validate.yml\na11y.yml",                   # multi-line: read would silently drop every line after the first
])
def test_a_workflow_outside_the_allowlist_is_refused_before_any_dispatch(tmp_path, workflows):
    rc, out, err, posts, dispatched = _run(
        tmp_path, {"validate.yml": [run_row()], "a11y.yml": [run_row()]}, env_extra={"WORKFLOWS": workflows})
    assert rc != 0, (out, err)
    assert "::error::dispatch-pr-ci:" in out + err, (out, err)
    assert dispatched == [], dispatched
    # the head resolves, so the PR is told: an `error` on both contexts and nothing else
    got = states(posts)
    assert got == {V: ["error"], A: ["error"]}, posts
    assert not (tmp_path / "pwned").exists()


@pytest.mark.parametrize("branch", ["--help", "-x", "a b", "a;b", "a$(id)", "a/../b", "", "a\"b", "a'b"])
def test_a_malformed_branch_is_refused_before_any_gh_call(tmp_path, branch):
    rc, out, err, posts, dispatched = _run(
        tmp_path, {"validate.yml": [run_row()], "a11y.yml": [run_row()]}, env_extra={"BRANCH": branch})
    assert rc != 0 and "::error::dispatch-pr-ci: refusing branch input" in out + err, (out, err)
    assert dispatched == [] and posts == []


def test_the_script_allowlist_matches_the_documented_default():
    """The allowlist in the script and the `workflows` default input must agree, or the
    default call (every refresh workflow) would be refused."""
    wf = yaml.safe_load(REUSABLE.read_text(encoding="utf-8"))
    default = (wf.get(True) or wf.get("on"))["workflow_call"]["inputs"]["workflows"]["default"].split()
    assert default == ["validate.yml", "a11y.yml"]
    assert "validate.yml | a11y.yml) ;;" in _script()


def test_a_refused_workflow_on_an_unresolvable_head_posts_nothing_but_still_fails_loudly(tmp_path):
    """The no-status case the PR bodies describe: refusal where no head SHA exists to post to."""
    rc, out, err, posts, dispatched = _run(
        tmp_path, {}, env_extra={"WORKFLOWS": "evil.yml"}, files=["no_sha"])
    assert rc != 0 and "::error::dispatch-pr-ci: refusing workflow" in out + err
    assert posts == [] and dispatched == []
    # FU-1216 (gate-w3bf bounce-2 c): the head warning must not promise a dispatch the refusal
    # path never makes, and must still say that no statuses are posted
    assert "a refused input dispatches nothing" in out + err and "no commit statuses will be posted" in out + err
