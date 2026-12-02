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
non-zero after printing each offender.

Allowlisted skips that did NOT occur are not errors: several are conditional on the
event (first-introduction of a ledger file) or the platform.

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


def pytest_runtest_logreport(report):
    # wasxfail marks an xfail outcome (reported as skipped); it is not a skip.
    if report.skipped and not hasattr(report, "wasxfail"):
        _skips.append((report.nodeid, _reason(report)))


def pytest_sessionfinish(session, exitstatus):
    path = os.environ.get(ENV_ALLOWLIST)
    if not path:
        return
    context = os.environ.get(ENV_CONTEXT)
    bad = unlisted(_skips, load_allowlist(path), context)
    session.config._ci_skip_gate_bad = bad
    if bad and session.exitstatus == 0:
        session.exitstatus = 1


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    bad = getattr(config, "_ci_skip_gate_bad", None)
    if os.environ.get(ENV_ALLOWLIST) is None:
        return
    terminalreporter.section("CI skip allowlist")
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
