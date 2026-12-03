"""CI skip allowlist: a skip that is not on the committed list fails the run (audit R14).

pytest plugin, loaded by tests/conftest.py but INACTIVE unless the environment
names an allowlist, so local runs are unaffected:

    GENAI_CI_SKIP_ALLOWLIST=tests/ci_skip_allowlist.json   # turns the gate on
    GENAI_CI_SKIP_CONTEXT=validate|refresh                  # which expected-skip set applies

Why: six tests skipped silently in the refresh "hard gate" (run 46264449111:
`1734 passed, 6 skipped` against validate's `1742 passed, 1 xfailed`) because the
checkout was shallow and dirty, and nobody saw it: `-q` printed no reasons and a
skip is green. A skip is a test that did not check anything. In CI every skip must
therefore be EXPECTED, by exact test id and a reason substring, with the context
it is expected in and a `why`. An unlisted skip (a new one, a changed reason, or
the same test skipping in a context it is not allowed in) makes the session exit
non-zero after printing each offender. Module-level skips (`pytest.skip(...,
allow_module_level=True)`, a top-level `pytest.importorskip`) arrive as skipped
COLLECT reports, not test reports, and are recorded too; their id is the module
path (e.g. `tests/test_x.py`). A missing or malformed allowlist file fails the run
with an `::error::` line, never a traceback.

Allowlisted skips that did NOT occur are not errors (several are conditional on the
event or the platform); entries for the active context that were never seen are
listed in the summary as a warning so stale ones get pruned.

File format: {"skips": [{"test": "<nodeid>", "reason": "<substring>",
"contexts": ["validate", ...], "why": "<one line>"}]}. `contexts` omitted = any.
"""

from __future__ import annotations

import json
import os

ENV_ALLOWLIST = "GENAI_CI_SKIP_ALLOWLIST"
ENV_CONTEXT = "GENAI_CI_SKIP_CONTEXT"

_skips: list[tuple[str, str]] = []


def load_allowlist(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    entries = doc.get("skips")
    if not isinstance(entries, list):
        raise ValueError(f"{path}: expected a top-level 'skips' list")
    for e in entries:
        missing = {"test", "reason", "why"} - set(e)
        if missing:
            raise ValueError(f"{path}: entry {e!r} lacks {sorted(missing)}")
    return entries


def unlisted(skips: list[tuple[str, str]], allowlist: list[dict], context: str | None) -> list[str]:
    """Return one message per skip that no allowlist entry covers."""
    bad = []
    for nodeid, reason in skips:
        ok = any(
            e["test"] == nodeid
            and e["reason"] in reason
            and (not e.get("contexts") or context in e["contexts"])
            for e in allowlist
        )
        if not ok:
            bad.append(f"{nodeid}: {reason!r}")
    return bad


def _reason(report) -> str:
    lr = report.longrepr
    text = lr[2] if isinstance(lr, tuple) and len(lr) == 3 else str(lr)
    return text[len("Skipped: "):] if text.startswith("Skipped: ") else text


def _record(report):
    # wasxfail marks an xfail outcome (reported as skipped); it is not a skip.
    if report.skipped and not hasattr(report, "wasxfail"):
        _skips.append((report.nodeid, _reason(report)))


def pytest_runtest_logreport(report):
    _record(report)


def pytest_collectreport(report):
    # Module-level skips never produce a test report: they skip the whole module at collection.
    _record(report)


def pytest_sessionfinish(session, exitstatus):
    path = os.environ.get(ENV_ALLOWLIST)
    if not path:
        return
    context = os.environ.get(ENV_CONTEXT)
    try:
        allowlist = load_allowlist(path)
    except (OSError, ValueError) as exc:  # missing file, bad JSON (a ValueError), bad shape
        session.config._ci_skip_gate_error = f"cannot read skip allowlist {path!r}: {exc}"
        session.exitstatus = 1
        return
    bad = unlisted(_skips, allowlist, context)
    session.config._ci_skip_gate_bad = bad
    session.config._ci_skip_gate_stale = stale(_skips, allowlist, context)
    # 5 = nothing collected: a session whose only content was a module-level skip.
    if bad and session.exitstatus in (0, 5):
        session.exitstatus = 1


def stale(skips: list[tuple[str, str]], allowlist: list[dict], context: str | None) -> list[str]:
    """Entries applicable to this context that matched no skip in this run."""
    seen = {(n, r) for n, r in skips}
    return [e["test"] for e in allowlist
            if (not e.get("contexts") or context in e["contexts"])
            and not any(n == e["test"] and e["reason"] in r for n, r in seen)]


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    if os.environ.get(ENV_ALLOWLIST) is None:
        return
    terminalreporter.section("CI skip allowlist")
    err = getattr(config, "_ci_skip_gate_error", None)
    if err:
        terminalreporter.write_line(f"::error::{err}", red=True)
        return
    bad = getattr(config, "_ci_skip_gate_bad", None)
    if bad:
        terminalreporter.write_line(
            f"FAIL: {len(bad)} skip(s) not on the allowlist "
            f"({os.environ[ENV_ALLOWLIST]}, context={os.environ.get(ENV_CONTEXT)!r}). A skipped "
            "test checked nothing; fix the cause (shallow clone, dirty tree, missing dependency) "
            "or add a justified entry.", red=True)
        for line in bad:
            terminalreporter.write_line(f"  UNLISTED SKIP {line}", red=True)
    else:
        terminalreporter.write_line(f"ok: {len(_skips)} skip(s), every one on the allowlist")
    for t in getattr(config, "_ci_skip_gate_stale", None) or []:
        terminalreporter.write_line(f"::warning::allowlist entry never seen in this run (stale?): {t}")
